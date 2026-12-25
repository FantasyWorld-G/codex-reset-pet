(() => {
  if (location.origin !== 'https://x.com') return [];
  if (location.pathname.startsWith('/i/flow/login')) return 'login';
  if (!/^\/thsottiaux\/?$/.test(location.pathname)) return [];
  if (document.querySelector("iframe[src*='captcha'], iframe[src*='challenge']")) return 'challenge';
  const rows = [];
  for (const article of document.querySelectorAll('article')) {
    if (article.parentElement.closest('article')) continue;
    const own = element => element.closest('article') === article &&
      !element.parentElement.closest("[data-slot='embedded-tweet-frame'], [data-testid='quoteTweet'], [role='link']");
    const link = [...article.querySelectorAll("a[href*='/status/']")].find(own);
    const match = link?.getAttribute('href').match(/^\/thsottiaux\/status\/(\d{16,20})$/i);
    if (!match) continue;
    const body = [...article.querySelectorAll("[data-testid='tweetText'], div[dir='auto'].whitespace-pre-wrap")].find(own);
    rows.push({id: match[1], body: (body?.innerText || '').trim().slice(0, 32000)});
    if (rows.length >= 30) break;
  }
  if (!rows.length && document.readyState === 'complete' && !document.querySelector('article')) {
    if (document.querySelector("input[autocomplete='username'], [data-testid='LoginForm_Login_Button']")) return 'login';
    return 'blank';
  }
  return rows;
})()
