import pathlib

# Patch 1: truthy() ranges::starts_with
p = pathlib.Path("src/helpers/MiscFunctions.cpp")
s = p.read_text()

old = (
    'bool truthy(const std::string& str) {\n'
    '    using std::operator""sv;\n'
    '\n'
    '    if (str == "1"sv)\n'
    '        return true;\n'
    '\n'
    '    // clang-format off\n'
    '    auto str_view = str | std::views::transform([](unsigned char ch) -> char {\n'
    '        return sc<char>(std::tolower(ch));\n'
    '    });\n'
    '\n'
    '    return [&](auto&&... prefixes) -> bool {\n'
    '        return (... || std::ranges::starts_with(str_view, prefixes));\n'
    '    }("true"sv, "yes"sv, "on"sv);\n'
    '    // clang-format on\n'
    '}'
)

new = (
    'bool truthy(const std::string& str) {\n'
    '    using std::operator""sv;\n'
    '\n'
    '    if (str == "1"sv)\n'
    '        return true;\n'
    '\n'
    '    std::string lower;\n'
    '    lower.reserve(str.size());\n'
    '    for (unsigned char ch : str)\n'
    '        lower.push_back(sc<char>(std::tolower(ch)));\n'
    '\n'
    '    for (const auto& prefix : {"true"sv, "yes"sv, "on"sv}) {\n'
    '        if (lower.size() >= prefix.size() && lower.compare(0, prefix.size(), prefix) == 0)\n'
    '            return true;\n'
    '    }\n'
    '    return false;\n'
    '}'
)

if old in s:
    p.write_text(s.replace(old, new))
    print("PATCHED truthy() exact")
else:
    needle = "return (... || std::ranges::starts_with(str_view, prefixes));"
    repl = (
        "return (... || [&](auto&& pfx) { "
        "if (str_view.size() < pfx.size()) return false; "
        "auto it = str_view.begin(); "
        "for (char c : pfx) { if (*it++ != c) return false; } "
        "return true; "
        "}(prefixes));"
    )
    if needle in s:
        p.write_text(s.replace(needle, repl))
        print("PATCHED truthy() fallback")
    else:
        print("WARN: truthy pattern not found, no patch applied")

# Patch 2: std::string::subview (C++26) -> std::string_view(str).substr()
import re
for fp in pathlib.Path("src").rglob("*.cpp"):
    txt = fp.read_text()
    if ".subview(" in txt:
        # request.subview(i, 2) -> std::string_view(request).substr(i, 2)
        txt2 = re.sub(r'([A-Za-z_]\w*)\.subview\(', r'std::string_view(\1).substr(', txt)
        fp.write_text(txt2)
        print("PATCHED subview in", fp)
