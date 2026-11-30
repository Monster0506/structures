web = import("../modules/web.v");

function greet(ctx) {
    if (web.has(ctx.query, "name")) { return web.text("Hello, " + ctx.query.name) };
    return web.text("Hello, stranger")
};

routes = [
    web.route("GET", "/greet", greet)
];

web.serve(routes, 8083, -1);
