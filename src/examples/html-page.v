web = import("../modules/web.v");

home = "<html><body><h1>Vertex Web</h1><ul><li><a href=\"/about\">About</a></li></ul></body></html>";
about = "<html><body><h1>About</h1><p>Built on Vertex.</p></body></html>";

routes = [
    web.route("GET", "/", function(ctx) { return web.html(home) }),
    web.route("GET", "/about", function(ctx) { return web.html(about) })
];

web.serve(routes, 8085, -1);
