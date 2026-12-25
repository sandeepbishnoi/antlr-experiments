"""Use a SQL parser to decide which tokens a model may write next."""
from lark import Lark, Token

END = "<end>"


class Guardrail:
    def __init__(self, grammar):
        self.lark = Lark(grammar, parser="lalr", lexer="basic")
        self.literals = {t.pattern.value: t.name for t in self.lark.terminals
                         if t.pattern.type == "str"}

    def start(self):
        """State = parser, terminals it accepts next, unfinished word, last character."""
        parser = self.lark.parse_interactive("")
        return parser, parser.accepts(), "", " "

    def allowed(self, state, vocabulary):
        """The tokens that keep the query on a path to valid SQL."""
        return [t for t in vocabulary if self.advance(state, t) is not None]

    def advance(self, state, token):
        """Return the state after `token`, or None if it can't come next."""
        parser, accepts, word, last = state
        if token == END:
            done = self._feed(parser, accepts, word)
            return (*done, "", last) if done and "$END" in done[1] else None
        for ch in token:
            if ch.isalnum() or ch == "_":
                word += ch
                if not self._could_become(accepts, word):
                    return None
            else:
                fed = self._feed(parser, accepts, word)
                if fed and ch != " ":
                    fed = self._feed(*fed, ch)
                if fed is None or (ch == " " and last == " "):
                    return None
                (parser, accepts), word = fed, ""
            last = ch
        return parser, accepts, word, last

    def _could_become(self, accepts, word):
        """Can this half-written word still grow into something allowed?"""
        if word.isdigit():
            return "NUMBER" in accepts and len(word) <= 6
        return any(text.startswith(word) and name in accepts
                   for text, name in self.literals.items())

    def _feed(self, parser, accepts, text):
        """Hand one finished word or symbol to the parser."""
        if not text:
            return parser, accepts
        name = "NUMBER" if text.isdigit() else self.literals.get(text)
        if name not in accepts:
            return None
        parser = parser.copy()
        parser.feed_token(Token(name, text))
        return parser, parser.accepts()


def generate(guardrail, pick, vocabulary, max_tokens=200):
    """Let `pick` choose tokens, but only from the ones the parser allows."""
    state, text = guardrail.start(), ""
    for _ in range(max_tokens):
        token = pick(guardrail.allowed(state, vocabulary))
        if token == END:
            return text, True
        state = guardrail.advance(state, token)
        text += token
    return text, False          # ran out of tokens: the query is unfinished
