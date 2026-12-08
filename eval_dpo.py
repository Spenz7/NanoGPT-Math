import sys
import os
import pickle
import torch
from model import GPT, GPTConfig

device = 'cuda' if torch.cuda.is_available() else 'cpu'
max_new_tokens = 200
temperature = 0.6
top_k = 150

with open("sft/meta.pkl", "rb") as f:
    meta = pickle.load(f)
stoi, itos = meta["stoi"], meta["itos"]
def encode(s): return [stoi[c] for c in s]
def decode(l): return ''.join([itos[i] for i in l])

ckpt_path = "dpo/dpo.pt"
checkpoint = torch.load(ckpt_path, map_location=device)
gptconf = GPTConfig(**checkpoint['model_args'])
gpt = GPT(gptconf).to(device)
try:
    state_dict = checkpoint['model']
except KeyError:
    state_dict = checkpoint['model_state_dict']
unwanted_prefix = '_orig_mod.'
for k in list(state_dict.keys()):
    if k.startswith(unwanted_prefix):
        state_dict[k[len(unwanted_prefix):]] = state_dict.pop(k)
gpt.load_state_dict(state_dict)
gpt.eval()

test_set = [
    "79-7=?", "74+8=?", "1*x=6,x=?", "x+55=95,x=?",
    "17+19=?", "3*17=?", "72/4=?", "15-8=?", "50/5=?",
    "9*9=?", "64/8=?", "12+28=?", "6*13=?", "81/9=?",
    "45-23=?", "7*8=?", "56/7=?", "33+67=?", "25-17=?",
    "4*25=?", "48/12=?", "50+50=?", "75-50=?", "11*11=?",
    "72-x=34,x=?", "x*11=44,x=?", "x+25=75,x=?", "x-15=30,x=?",
    "x*7=63,x=?", "x/8=6,x=?", "x+18=42,x=?", "x-12=24,x=?",
    "x*9=81,x=?", "x/6=9,x=?", "x+33=90,x=?", "x-28=15,x=?",
    "75-x=25,x=?", "48/x=6,x=?", "15+x=40,x=?", "x-8=12,x=?",
    "56/x=7,x=?", "27+x=50,x=?", "x-20=15,x=?", "72/x=8,x=?",
    "36+x=60,x=?", "x-10=25,x=?", "84/x=7,x=?", "19+x=45,x=?",
    "1+1=?", "99-98=?", "1*10=?", "50/1=?", "25/5=?",
    "49+1=?", "50-1=?", "25*4=?", "40/4=?", "x+0=15,x=?",
    "36/6=?", "49/7=?", "81/9=?", "64/8=?", "48/12=?",
    "50/10=?", "39/13=?", "28/14=?", "30/15=?",
    "x*5=50,x=?", "x+40=80,x=?", "x-35=20,x=?", "x/7=7,x=?",
    "44-x=22,x=?", "60/x=10,x=?", "x+55=90,x=?", "x-60=40,x=?"
]

expected_answers = {
    "79-7=?": "72", "74+8=?": "82", "1*x=6,x=?": "6", "x+55=95,x=?": "40",
    "17+19=?": "36", "3*17=?": "51", "72/4=?": "18", "15-8=?": "7", "50/5=?": "10",
    "9*9=?": "81", "64/8=?": "8", "12+28=?": "40", "6*13=?": "78", "81/9=?": "9",
    "45-23=?": "22", "7*8=?": "56", "56/7=?": "8", "33+67=?": "100", "25-17=?": "8",
    "4*25=?": "100", "48/12=?": "4", "50+50=?": "100", "75-50=?": "25", "11*11=?": "121",
    "72-x=34,x=?": "38", "x*11=44,x=?": "4", "x+25=75,x=?": "50", "x-15=30,x=?": "45",
    "x*7=63,x=?": "9", "x/8=6,x=?": "48", "x+18=42,x=?": "24", "x-12=24,x=?": "36",
    "x*9=81,x=?": "9", "x/6=9,x=?": "54", "x+33=90,x=?": "57", "x-28=15,x=?": "43",
    "75-x=25,x=?": "50", "48/x=6,x=?": "8", "15+x=40,x=?": "25", "x-8=12,x=?": "20",
    "56/x=7,x=?": "8", "27+x=50,x=?": "23", "x-20=15,x=?": "35", "72/x=8,x=?": "9",
    "36+x=60,x=?": "24", "x-10=25,x=?": "35", "84/x=7,x=?": "12", "19+x=45,x=?": "26",
    "1+1=?": "2", "99-98=?": "1", "1*10=?": "10", "50/1=?": "50", "25/5=?": "5",
    "49+1=?": "50", "50-1=?": "49", "25*4=?": "100", "40/4=?": "10", "x+0=15,x=?": "15",
    "36/6=?": "6", "49/7=?": "7", "81/9=?": "9", "64/8=?": "8", "48/12=?": "4",
    "50/10=?": "5", "39/13=?": "3", "28/14=?": "2", "30/15=?": "2",
    "x*5=50,x=?": "10", "x+40=80,x=?": "40", "x-35=20,x=?": "55", "x/7=7,x=?": "49",
    "44-x=22,x=?": "22", "60/x=10,x=?": "6", "x+55=90,x=?": "35", "x-60=40,x=?": "100"
}

print(f"Testing on {len(test_set)} problems...")
print("=" * 60)

correct_count = 0
wrong = []

with torch.no_grad():
    for i, prompt in enumerate(test_set):
        prompt_ids = encode(prompt)
        x = torch.tensor([prompt_ids], dtype=torch.long, device=device)
        y, _ = gpt.generate(x, max_new_tokens, temperature=temperature, top_k=top_k)
        generated_text = decode(y[0].view(-1).tolist())
        answer_part = generated_text[len(prompt):].split('\n')[0].strip()
        expected = expected_answers[prompt]
        is_correct = expected in answer_part
        if is_correct:
            correct_count += 1
            print(f"  PASS  {prompt:25s} -> {answer_part[:50]}")
        else:
            wrong.append((prompt, expected, answer_part))
            print(f"  FAIL  {prompt:25s} -> got: {answer_part[:40]!r}  (expected {expected})")

print("=" * 60)
print(f"RESULT: {correct_count}/{len(test_set)} correct — {correct_count/len(test_set)*100:.1f}% accuracy")
if wrong:
    print(f"\nWrong answers ({len(wrong)}):")
    for prompt, exp, got in wrong:
        print(f"  {prompt:25s}  expected={exp}  got={got[:40]!r}")
