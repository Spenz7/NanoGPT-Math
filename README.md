# NanoGPT-Math

Fine-tuning a character-level NanoGPT model with Direct Preference Optimization (DPO) to solve arithmetic and single-variable algebra problems. Achieves **~88% accuracy** on a 75-question test set covering addition, subtraction, multiplication, division, and algebra.

## Setup

1. **Download the pretrained SFT model** (`gpt.pt`) from [this link](https://drive.google.com/file/d/1gIZw-HAB-tHtEYCmNugwlIV7R3WsgjjZ/view?usp=sharing) and place it in `./sft/`.

2. **Install dependencies**
   ```bash
   pip install torch numpy transformers datasets tiktoken wandb tqdm matplotlib
   ```

## Training

Open and run `dpo/dpoFinal.ipynb` step by step. A GPU is recommended — training takes ~40 minutes for 10 epochs on a T4 GPU (e.g. Google Colab).

If running on Colab, use `dpoTest(forColab).ipynb` instead — it handles repo cloning and path adjustments automatically.

## Evaluating accuracy

Run the eval script from the project root:

```bash
python eval_dpo.py
```

This tests the trained `dpo/dpo.pt` model against 75 problems and prints per-question results and a final accuracy score.
