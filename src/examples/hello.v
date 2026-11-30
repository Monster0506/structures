web = import("../modules/web.v");

routes = [
    web.route("GET", "/", function(ctx) { return web.text("Hello from Vertex") }),
    web.route("GET", "/hi/:name", function(ctx) { return web.text("Hi, " + ctx.params.name) })
];

web.serve(routes, 8081, -1);
