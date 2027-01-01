task safe_echo(msg: TEXT) -> TEXT:
    capture exec ["echo", msg] = out or return ""
    return out

arg 1 or "ready" = mode
imm reply = safe_echo(mode)
show "reply={reply}"

test "safe exec output":
    assert_eq(safe_echo("chant"), "chant")
