web = import("../modules/web.v");

function makeCounter() {
    count = 0;
    return function(ctx) {
        set count = count + 1;
        return web.text("Visits: " + string(count))
    }
};

routes = [
    web.route("GET", "/visits", makeCounter())
];

web.serve(routes, 8086, -1);
