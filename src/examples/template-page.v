web = import("../modules/web.v");
template = import("../modules/template.v");

page = "<html><body><h1>Hello {{name}}</h1><p>Your note: {{note}}</p></body></html>";

function show(ctx) {
    note = "none";
    if (web.has(ctx.query, "note")) { set note = ctx.query.note };
    return web.html(template.render(page, {"name": "Ada", "note": note}))
};

routes = [
    web.route("GET", "/", show)
];

web.serve(routes, 8087, -1);
