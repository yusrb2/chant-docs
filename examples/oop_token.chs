record Token:
    priv raw: TEXT
    priv uses: NUMBER

impl Token:
    pub task new(raw: TEXT) -> Self:
        return Self(raw: raw, uses: 0)

    pub task consume(mut self) -> TEXT:
        self.uses += 1
        return self.raw

    pub task used_count(self) -> NUMBER:
        return self.uses

mut tok = Token.new("session-abc")
imm val = tok.consume()
show "token={val} uses={tok.used_count()}"

test "token private field encapsulation":
    mut t = Token.new("k1")
    assert_eq(t.used_count(), 0)
    assert_eq(t.consume(), "k1")
    assert_eq(t.used_count(), 1)
