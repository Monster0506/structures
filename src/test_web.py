import socket
import threading
import time
import unittest
from pathlib import Path

from evaluator import evaluate_source


MAIN = Path(__file__).with_name("main.v")

PRELUDE = '''web = import("modules/web.v");
home = function(ctx) { return web.text("home") };
posted = function(ctx) { return web.text("posted") };
user = function(ctx) {
    if (web.has(ctx.query, "q")) { return web.json({"id": ctx.params.id, "q": ctx.query.q}) };
    return web.json({"id": ctx.params.id})
};
search = function(ctx) {
    if (web.has(ctx.query, "q")) { return web.text(ctx.query.q) };
    return web.text("none")
};
function makeCounter() {
    count = 0;
    return function(ctx) {
        set count = count + 1;
        return web.text(string(count))
    }
};
routes = [web.route("GET", "/", home), web.route("POST", "/", posted), web.route("GET", "/user/:id", user), web.route("GET", "/search", search), web.route("GET", "/count", makeCounter())];
'''


def request(method, path, query="{}"):
    return ('{"method": "%s", "path": "%s", "query": %s, "headers": {}, "body": ""}'
            % (method, path, query))


def read_body(port, payload):
    for _ in range(100):
        try:
            sock = socket.create_connection(("127.0.0.1", port), timeout=5)
            break
        except OSError:
            time.sleep(0.05)
    else:
        raise AssertionError("server did not accept connections")
    with sock:
        sock.sendall(payload)
        data = b""
        while chunk := sock.recv(4096):
            data += chunk
    return data.split(b"\r\n\r\n", 1)[1].decode()


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


class WebTests(unittest.TestCase):
    def test_dispatch_routes_requests(self):
        cases = [
            ("GET", "/", "{}", 200, "home"),
            ("POST", "/", "{}", 200, "posted"),
            ("GET", "/user/42", '{"q": "x"}', 200, '{"id":"42","q":"x"}'),
            ("GET", "/user/42", "{}", 200, '{"id":"42"}'),
            ("GET", "/search", '{"q": "cats"}', 200, "cats"),
            ("GET", "/search", "{}", 200, "none"),
            ("DELETE", "/", "{}", 405, "Method Not Allowed"),
            ("GET", "/nope", "{}", 404, "Not Found"),
            ("GET", "/user/", "{}", 404, "Not Found"),
        ]
        for method, path, query, status, body in cases:
            with self.subTest(method=method, path=path, query=query):
                _, env = evaluate_source(
                    PRELUDE + "result = web.dispatch(routes, %s);" % request(method, path, query),
                    source_path=MAIN)
                self.assertEqual(env["result"]["status"], status)
                self.assertEqual(env["result"]["body"], body)

    def test_closure_state_persists_across_dispatches(self):
        _, env = evaluate_source(
            PRELUDE + "first = web.dispatch(routes, %s);"
            "second = web.dispatch(routes, %s);" % (request("GET", "/count"), request("GET", "/count")),
            source_path=MAIN)
        self.assertEqual(env["first"]["body"], "1")
        self.assertEqual(env["second"]["body"], "2")

    def test_invalid_handler_results_become_500(self):
        handlers = [
            "5",
            '"text"',
            '{"status": 200, "body": "x"}',
            '{"status": "200", "contentType": "text/plain", "body": "x"}',
            '{"status": 999, "contentType": "text/plain", "body": "x"}',
            '{"status": 200, "contentType": "text/plain", "body": 7}',
        ]
        for handler in handlers:
            with self.subTest(handler=handler):
                _, env = evaluate_source(
                    'web = import("modules/web.v");'
                    'routes = [web.route("GET", "/bad", function(ctx) { return %s })];'
                    'result = web.dispatch(routes, %s);' % (handler, request("GET", "/bad")),
                    source_path=MAIN)
                self.assertEqual(env["result"]["status"], 500)
                self.assertEqual(env["result"]["body"], "Handler returned an invalid response")

    def test_serve_answers_requests_then_stops_at_limit(self):
        port = free_port()
        source = PRELUDE + "served = web.serve(routes, %d, 2);" % port
        outcome = {}

        def run_server():
            try:
                _, env = evaluate_source(source, source_path=MAIN)
                outcome["served"] = env["served"]
            except Exception as error:
                outcome["error"] = repr(error)

        server = threading.Thread(target=run_server, daemon=True)
        server.start()
        first = read_body(port, b"GET /user/7?q=hi HTTP/1.1\r\nHost: x\r\n\r\n")
        second = read_body(port, b"GET /user/8 HTTP/1.1\r\nHost: x\r\n\r\n")
        server.join(10)
        self.assertFalse(server.is_alive(), outcome)
        self.assertEqual(outcome, {"served": 2})
        self.assertEqual(first, '{"id":"7","q":"hi"}')
        self.assertEqual(second, '{"id":"8"}')


if __name__ == "__main__":
    unittest.main()
