has = native("object.has", ["object", "key"]);
split = native("text.split", ["text", "separator"]);
entities = {"&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;"};

function escape(value) {
    out = "";
    i = 0;
    while (i < length(value)) {
        ch = value[i];
        if (has(entities, ch)) { set out = out + entities[ch] } else { set out = out + ch };
        set i = i + 1
    };
    return out
};

function render(template, values) {
    pieces = split(template, "{{");
    out = pieces[0];
    i = 1;
    while (i < length(pieces)) {
        parts = split(pieces[i], "}}");
        if (length(parts) != 2) { assert false, "Template placeholder is not closed" };
        if (has(values, parts[0]) == false) { assert false, "Template key is missing" };
        set out = out + escape(string(values[parts[0]])) + parts[1];
        set i = i + 1
    };
    return out
};
