web = import("../modules/web.v");

routes = [
    web.route("POST", "/echo", function(ctx) { return web.text("You sent: " + ctx.body) })
];

web.serve(routes, 8084, -1);
