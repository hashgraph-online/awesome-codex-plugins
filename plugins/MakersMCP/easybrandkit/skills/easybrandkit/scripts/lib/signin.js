"use strict";

// The user name and the password in an address, given to the browser when the
// site asks for them. The kits that open a site in a browser have this file
// as it is.
//
// An address can hold the two, as https://name:password@staging.acme.com.
// Opened with them in it, a page has them too (seen on Chrome 155): every
// script on it reads them from document.URL and document.baseURI, Chrome
// refuses what the page asks for by a relative address, as fetch("/api/words")
// of the page or of a worker ("Request cannot be constructed from a URL that
// includes credentials"), so a page that gets its words that way shows its own
// error in their place, and the browser writes the two into its history on the
// disk. So the browser gets the address without them, and the two as the
// answer to its question (Fetch.authRequired, which it asks once Fetch.enable
// had handleAuthRequests), as a person types them into its own window. It then
// sends them by itself with the page's pictures, scripts and data, and in
// every other tab. It asks only for what Fetch holds, though, and a page can be
// open to all while its style sheets, pictures and data are not: so all that is
// asked of the site is held for the kit too (patterns), and let on at once. A
// service worker's own script alone is not: Chrome shows it to no Fetch, and
// signs it only once something else of the site was, so on an open page whose
// one file behind the sign-in is that script the worker is not registered.

// The user name or the password as Chrome reads it from an address: an escape
// of a character that shows, or of UTF-8, is that character, and any other
// stands as it is written.
const plain = (part) =>
  part.replace(/%(?:[2-6][0-9a-f]|7[0-9a-e])|(?:%[89a-f][0-9a-f])+/gi, (escapes) => {
    try {
      return decodeURIComponent(escapes);
    } catch {
      return escapes;
    }
  });

// The site of an http address at https: on the port it names, or on 443.
function overHttps(url) {
  const secure = new URL(url);
  secure.protocol = "https:";
  return secure.origin;
}

// What one browser is given of them: by site, its scheme, host and port, from
// the addresses it opens.
function signIns() {
  const held = new Map();
  const answered = new Set();
  return {
    // The address to open in place of `address`: without its user name and its
    // password, which are kept for its site, or as it is, where it has none.
    openAs(address) {
      let url;
      try {
        url = new URL(address);
      } catch {
        return address;
      }
      if (!/^https?:$/.test(url.protocol) || !(url.username || url.password)) return address;
      const two = { username: plain(url.username), password: plain(url.password) };
      url.username = "";
      url.password = "";
      held.set(url.origin, two);
      // An http address can end at https on the same host, as the browser
      // goes there by itself for a name it knows to ask for https (every .dev
      // one), and took the two along when the address held them.
      if (url.protocol === "http:") held.set(overHttps(url), two);
      return url.href;
    },
    // Whether the browser is to ask (handleAuthRequests).
    get any() {
      return held.size > 0;
    },
    // All that is asked of the sites the two are held for, as patterns of
    // Fetch.enable, beside the documents a kit holds. Without them nobody
    // answered for a file behind the sign-in on a page that is open, and the
    // browser waited for it, and the page with it, without end.
    get patterns() {
      return [...held.keys()].map((origin) => ({ urlPattern: `${origin}/*`, requestStage: "Request" }));
    },
    // The answer to a question of the browser's, the params of its
    // Fetch.authRequired, as Fetch.continueWithAuth takes it: the two of the
    // site that asks, once for each request, so a wrong password ends as it
    // does in a browser that was given it in the address. A site none was
    // given for, a proxy, and a second question get the browser's own answer.
    answer({ requestId, authChallenge: { source, origin } = {} }) {
      const own = source === "Server" && !answered.has(requestId) ? held.get(origin) : undefined;
      answered.add(requestId);
      return own ? { response: "ProvideCredentials", ...own } : { response: "Default" };
    },
  };
}

module.exports = { signIns };
