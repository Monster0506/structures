web = import("../modules/web.v");

items = {"1": {"name": "tea", "price": 3}, "2": {"name": "cake", "price": 5}};

function findItem(ctx) {
    if (web.has(items, ctx.params.id)) { return web.json(items[ctx.params.id]) };
    return web.response(404, "text/plain; charset=utf-8", "No such item")
};

routes = [
    web.route("GET", "/items/:id", findItem)
];

web.serve(routes, 8082, -1);
