export default {
  async fetch(request, env) {
    const { pathname } = new URL(request.url);

    if (pathname === "/api" || pathname.startsWith("/api/")) {
      if (!env.API_ORIGIN) {
        return Response.json(
          { detail: "The API_ORIGIN Worker setting has not been configured." },
          { status: 503 },
        );
      }

      let apiOrigin;
      try {
        apiOrigin = new URL(env.API_ORIGIN);
      } catch {
        return Response.json(
          { detail: "The API_ORIGIN Worker setting must be a valid URL." },
          { status: 500 },
        );
      }

      if (
        !["http:", "https:"].includes(apiOrigin.protocol) ||
        apiOrigin.pathname !== "/" ||
        apiOrigin.search ||
        apiOrigin.hash
      ) {
        return Response.json(
          { detail: "API_ORIGIN must be an HTTP(S) origin without a path." },
          { status: 500 },
        );
      }

      const requestUrl = new URL(request.url);
      const apiUrl = new URL(
        `${requestUrl.pathname}${requestUrl.search}`,
        apiOrigin,
      );

      return fetch(new Request(apiUrl, request), { redirect: "manual" });
    }

    return env.ASSETS.fetch(request);
  },
};
