The managed WebView2 Core assembly and the three architecture-specific loaders are unmodified files from [Microsoft.Web.WebView2 1.0.3650.58](https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.3650.58). See LICENSE.txt and NOTICE.txt for redistribution details.

The original NuGet package has SHA-256 `911a472128c82ac8baa0c486c23342cc9dd6e7dc50d754e676726642ca065c60`. The managed assembly comes from `lib/net462`. The loaders retain their `runtimes/win-*/native` paths. The Windows installer builds TiboReader.exe from TiboReader.cs using the local .NET Framework compiler.

The reader runs only during manual refresh. Its profile belongs under the pet's data directory, outside the source and release package.
