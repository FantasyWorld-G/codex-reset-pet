using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;

// No visible window, navigation controls or connection to the desktop's account.
static class TiboReader
{
    const string Profile = "https://x.com/thsottiaux";
    static string failure;
    static CoreWebView2Controller controller;

    sealed class SilentHost : Form
    {
        protected override bool ShowWithoutActivation { get { return true; } }
        protected override CreateParams CreateParams {
            get {
                var cp = base.CreateParams;
                cp.ExStyle |= 0x080000A0; // WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | WS_EX_TRANSPARENT
                return cp;
            }
        }
    }

    [STAThread]
    static void Main(string[] args)
    {
        Console.OutputEncoding = new UTF8Encoding(false);
        // A hidden HWND can suspend timeline rendering. A transparent, click-through
        // host keeps rendering enabled without taking focus or occupying the taskbar.
        using (var host = new SilentHost { ShowInTaskbar = false, Opacity = 0,
                FormBorderStyle = FormBorderStyle.None, ClientSize = new Size(1120, 1600) })
        {
            host.Show();
            host.BeginInvoke(new Action(async delegate {
                try { Console.WriteLine(await Read(host, args[0])); }
                catch (WebView2RuntimeNotFoundException) { Console.WriteLine("runtime"); }
                catch (Exception e) { Console.Error.WriteLine(e.GetType().Name); Console.WriteLine("unavailable"); }
                finally {
                    if (controller != null) controller.Close();
                    Application.ExitThread();
                }
            }));
            Application.Run();
        }
    }

    static async Task<string> Read(Form host, string data)
    {
        var env = await CoreWebView2Environment.CreateAsync(null, data);
        controller = await env.CreateCoreWebView2ControllerAsync(host.Handle);
        controller.Bounds = host.ClientRectangle;
        var page = controller.CoreWebView2;
        page.Settings.AreHostObjectsAllowed = false;
        page.Settings.IsWebMessageEnabled = false;
        page.Settings.AreDefaultScriptDialogsEnabled = false;
        page.Settings.AreDevToolsEnabled = false;
        page.Settings.IsPasswordAutosaveEnabled = false;
        page.Settings.IsGeneralAutofillEnabled = false;
        page.IsMuted = true;
        page.NewWindowRequested += (s,e) => e.Handled = true;
        page.DownloadStarting += (s,e) => e.Cancel = true;
        page.PermissionRequested += (s,e) => e.State = CoreWebView2PermissionState.Deny;
        page.BasicAuthenticationRequested += (s,e) => e.Cancel = true;
        page.NavigationStarting += (s,e) => {
            if (e.Uri.TrimEnd('/') != Profile) {
                failure = e.Uri.StartsWith("https://x.com/i/flow/login") ? "login" : "redirect";
                e.Cancel = true;
            }
        };
        page.NavigationCompleted += (s,e) => {
            if (failure != null) return;
            if (e.HttpStatusCode >= 400) failure = "http" + e.HttpStatusCode;
            else if (!e.IsSuccess) failure = "network";
        };
        var script = File.ReadAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "posts.js"));
        var elapsed = Stopwatch.StartNew();
        page.Navigate(Profile);
        long first = -1;
        long blankSince = -1;
        long deadline = 55000;
        bool retried = false;
        while (elapsed.ElapsedMilliseconds < deadline) {
            await Task.Delay(400);
            if (failure != null) return failure;
            if (page.Source.TrimEnd('/') != Profile) continue;
            var result = await page.ExecuteScriptAsync(script);
            if (result == "\"challenge\"") return "challenge";
            if (result == "\"login\"") return "login";
            // Only retry a completed but empty page. A slow first load must
            // not use up the second navigation's entire time allowance.
            if (!retried && result == "\"blank\"") {
                if (blankSince < 0) blankSince = elapsed.ElapsedMilliseconds;
                if (elapsed.ElapsedMilliseconds >= 26000 && elapsed.ElapsedMilliseconds - blankSince >= 3000) {
                    retried = true;
                    first = -1;
                    deadline = elapsed.ElapsedMilliseconds + 42000;
                    page.Reload();
                }
                continue;
            }
            blankSince = -1;
            if (!result.StartsWith("[{")) continue;
            if (first < 0) first = elapsed.ElapsedMilliseconds;
            if (elapsed.ElapsedMilliseconds - first >= 1500) return result;
        }
        return "empty";
    }
}
