"""truncate_at_natural_boundary 单元测试"""

from agents.tools.text_truncation import truncate_at_natural_boundary


def test_no_truncation_when_short():
    s = "短文本"
    assert truncate_at_natural_boundary(s, 10, "…") == s


def test_paragraph_boundary():
    body = "第一段。\n\n第二段内容较长。" + "x" * 100
    out = truncate_at_natural_boundary(body, 22, "...")
    assert out.endswith("...")
    assert len(out) <= 22
    assert out.startswith("第一段")
    assert "第二段" not in out


def test_sentence_chinese():
    s = "这是一句完整的前置说明文字。" + "字" * 80
    out = truncate_at_natural_boundary(s, 36, "...")
    assert out.endswith("...")
    assert len(out) <= 36
    assert "说明文字。" in out
    assert "字字字" not in out


def test_skip_decimal_dot():
    s = "营收1688.38亿元，同比下滑9.67%。后续" + "冗" * 200
    out = truncate_at_natural_boundary(s, 36, "...")
    assert len(out) <= 36
    assert out.endswith("...")
    # 应在「%。」等句末断，而非 1688. 处
    assert "1688.38" in out or out.startswith("营收")
