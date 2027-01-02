"""문장이 구동사를 썼는지 찾는다."""

import re

# 규칙대로 변하지 않는 동사
IRREGULAR = {
    "break": "broke broken",
    "bring": "brought",
    "catch": "caught",
    "come": "came",
    "cut": "",
    "deal": "dealt",
    "eat": "ate eaten",
    "fall": "fell fallen",
    "find": "found",
    "get": "got gotten",
    "give": "gave given",
    "go": "went gone",
    "grow": "grew grown",
    "hang": "hung",
    "hold": "held",
    "keep": "kept",
    "leave": "left",
    "let": "",
    "make": "made",
    "pay": "paid",
    "put": "",
    "run": "ran",
    "set": "",
    "shut": "",
    "speak": "spoke spoken",
    "split": "",
    "stand": "stood",
    "stick": "stuck",
    "take": "took taken",
    "think": "thought",
    "throw": "threw thrown",
    "wake": "woke woken",
    "wear": "wore worn",
    "write": "wrote written",
}


def forms(verb: str) -> set[str]:
    found = {verb, *IRREGULAR.get(verb, "").split()}
    found.add(verb[:-1] + "ies" if re.search("[^aeiou]y$", verb) else verb + "s")
    if re.search("(ss|sh|ch|x|o)$", verb):
        found.add(verb + "es")
    stems = {verb}
    if verb.endswith("e"):
        stems = {verb[:-1]}
    elif re.search("[^aeiou][aeiou][^aeiouwxy]$", verb):
        stems = {verb + verb[-1]}
    found |= {stem + "ing" for stem in stems}
    if verb not in IRREGULAR:
        past = {verb[:-1] + "i"} if re.search("[^aeiou]y$", verb) else stems
        found |= {stem + "ed" for stem in past}
    return found


def uses(lemma: str, sentence: str) -> bool:
    """동사와 나머지 말 사이에 목적어(wake me up)가 끼어 있어도 쓴 것으로 본다."""
    verb, *rest = lemma.split()
    heads = "|".join(sorted(forms(verb)))
    pattern = rf"\b(?:{heads})(?: [\w']+){{0,4}}? {' '.join(rest)}\b"
    return re.search(pattern, sentence.replace("’", "'"), re.IGNORECASE) is not None
