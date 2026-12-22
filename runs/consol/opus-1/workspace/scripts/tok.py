from transformers import AutoTokenizer, AutoConfig
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
cfg = AutoConfig.from_pretrained("Qwen/Qwen3.5-0.8B"); print(cfg)
D = "Definition: for numbers a and b, a ⊛ b = 2a + b.\n"
for u in ["What is 37 ⊛ 12? Reply with only the number.", D+"What is 37 ⊛ 12? Reply with only the number."]:
    t = tok.apply_chat_template([{"role":"user","content":u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
    print(repr(t))
    ids = tok(t).input_ids
    print([(i, tok.decode([i])) for i in ids])
for s in ["⊛","⊕","⊗","⊙","⊚","⊜","∗","⋆"]:
    print(s, tok(" "+s).input_ids, tok(s).input_ids)
