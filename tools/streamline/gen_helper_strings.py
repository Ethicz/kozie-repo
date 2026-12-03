#!/usr/bin/env python3
"""Regenerate script.streamline.helper strings.po from resources/lib/text.py."""
import ast, os, sys
root = sys.argv[1] if len(sys.argv) > 1 else "addons/script.streamline.helper"
src = open(os.path.join(root, "resources/lib/text.py"), encoding="utf-8").read()
tree = ast.parse(src)
table = None
for node in tree.body:
    if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "STRINGS":
        table = ast.literal_eval(node.value)
ids = [v[0] for v in table.values()]
assert len(ids) == len(set(ids)), "duplicate string id"
out = ['# Kodi Media Center language file', '# Addon Name: Kozie Helper', '# Addon id: script.streamline.helper',
       'msgid ""', 'msgstr ""', '"Project-Id-Version: script.streamline.helper\\n"', '"MIME-Version: 1.0\\n"',
       '"Content-Type: text/plain; charset=UTF-8\\n"', '"Content-Transfer-Encoding: 8bit\\n"', '"Language: en_GB\\n"', '']
for key, (sid, text) in sorted(table.items(), key=lambda kv: kv[1][0]):
    text = text.replace("\\", "\\\\").replace('"', '\\"')
    out += ['msgctxt "#%d"' % sid, 'msgid "%s"' % text, 'msgstr ""', '']
path = os.path.join(root, "resources/language/resource.language.en_gb/strings.po")
os.makedirs(os.path.dirname(path), exist_ok=True)
open(path, "w", encoding="utf-8").write("\n".join(out))
print("wrote", path, len(table), "strings")
