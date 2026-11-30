listen = native("net.listen", ["port"]);
accept = native("net.accept", ["listener"]);
respond = native("net.respond", ["conn", "status", "contentType", "body"]);
close = native("net.close", ["handle"]);
split = native("text.split", ["text", "separator"]);
has = native("object.has", ["object", "key"]);
stringify = native("json.stringify", ["value"]);
plain = "text/plain; charset=utf-8";

function route(method, pattern, handler) {
    return {"method": method, "pattern": pattern, "handler": handler}
};

function response(status, contentType, body) {
    return {"status": status, "contentType": contentType, "body": body}
};

function text(body) { return response(200, plain, body) };

function html(body) { return response(200, "text/html; charset=utf-8", body) };

function json(value) { return response(200, "application/json; charset=utf-8", stringify(value)) };

function matchParts(pattern, parts) {
    if (length(pattern) == 0) {
        if (length(parts) == 0) { return {} };
        return null
    };
    if (length(parts) == 0) { return null };
    rest = matchParts(tail(pattern), tail(parts));
    if (rest == null) { return null };
    if (length(pattern[0]) > 0 and pattern[0][0] == ":") {
        if (length(parts[0]) == 0) { return null };
        rest[tail(pattern[0])] = parts[0];
        return rest
    };
    if (pattern[0] != parts[0]) { return null };
    return rest
};

function matches(routes, parts) {
    if (length(routes) == 0) { return [] };
    params = matchParts(split(routes[0].pattern, "/"), parts);
    rest = matches(tail(routes), parts);
    if (params == null) { return rest };
    return [{"route": routes[0], "params": params}] + rest
};

function pick(found, method) {
    if (length(found) == 0) { return null };
    if (found[0].route.method == method) { return found[0] };
    return pick(tail(found), method)
};

function isResponse(result) {
    if (type(result) != "object") { return false };
    if (has(result, "status") == false or has(result, "contentType") == false or has(result, "body") == false) { return false };
    return type(result.status) == "number" and result.status >= 100 and result.status < 600 and type(result.contentType) == "string" and type(result.body) == "string"
};

function dispatch(routes, req) {
    found = matches(routes, split(req.path, "/"));
    hit = pick(found, req.method);
    if (hit == null) {
        if (length(found) == 0) { return response(404, plain, "Not Found") };
        return response(405, plain, "Method Not Allowed")
    };
    ctx = copy(req);
    ctx.params = hit.params;
    result = hit.route.handler(ctx);
    if (isResponse(result)) { return result };
    return response(500, plain, "Handler returned an invalid response")
};

function serve(routes, port, limit) {
    listener = listen(port);
    served = 0;
    while (limit < 0 or served < limit) {
        req = accept(listener);
        if (req != null) {
            reply = dispatch(routes, req);
            respond(req.conn, reply.status, reply.contentType, reply.body)
        };
        set served = served + 1
    };
    close(listener);
    return served
};
