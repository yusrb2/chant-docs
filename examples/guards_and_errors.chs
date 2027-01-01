task classify_score(score: NUMBER) -> TEXT:
    score < 0 -> return "invalid"
    score >= 90 -> return "A"
    score >= 75 -> return "B"
    return "C"

task parse_positive(raw: TEXT) -> Option<NUMBER>:
    to number raw = n or return None
    n <= 0 -> return None
    return Some(n)

imm val = parse_positive("42") or 0
show "score={val} grade={classify_score(val)}"

test "guard and option flow":
    assert_eq(classify_score(-1), "invalid")
    assert_eq(classify_score(92), "A")
    assert_eq(classify_score(80), "B")
    assert_eq(parse_positive("0") or -1, -1)
    assert_eq(parse_positive("15") or -1, 15)
