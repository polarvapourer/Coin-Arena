# Coin Arena

A small desktop app that runs a miniature randomised experiment on two local language models. A coin flip decides which model answers each revision question, you mark every answer yourself, and a bootstrap shows how wide the uncertainty around the accuracy gap is. With ten questions it is wide, which is the point.

The idea reuses one design choice from the Agent Arena preprint: random assignment of the agent to each session. Nothing else from the paper is reproduced here, and no automated judge is involved.

## Limits

- Ten questions cannot separate two models. Expect an interval that includes zero.
- You are the only marker, so the result reflects your own judgement.
- Models run through Ollama on your computer. On a CPU, 7B and 8B models can take 20 seconds or more per answer.
- The coin can give one model all the questions. The app tells you when that happens; run it again.
- This is a learning project, not a benchmark.

## Setup

You need Python 3.12 or newer with tkinter (included in the standard Windows installer) and Ollama running with at least two models installed.

```
ollama list
ollama pull qwen3.5:4b
ollama pull qwen2.5-coder:3b
```

No secrets are used, so there is no `.env` file. The app only talks to `http://localhost:11434`.

## Run

```
python app.py
```

Edit `questions.json` to use your own questions and answers. Each entry has a `question` and an `answer` field.

## Test

```
python -m unittest discover -s tests -v
```

## Download

Windows users can [download `Coin_Arena.exe`](https://github.com/polarvapourer/Coin-Arena/releases/download/v1.0.0/Coin_Arena.exe) or view the [latest release](https://github.com/polarvapourer/Coin-Arena/releases/latest). It is not code-signed, so Windows SmartScreen may warn you. Compare the file's SHA256 with the value in the release notes:

```
Get-FileHash .\CoinArena.exe -Algorithm SHA256
```

## Build the .exe yourself

```
pip install -r requirements-dev.txt
python -m unittest discover -s tests
python -m PyInstaller --noconfirm --onefile --windowed --name CoinArena --icon assets/coinarena.ico --add-data "assets/coinarena.ico;assets" --add-data "questions.json;." app.py
```

The program appears in `dist\`.

## References

Arena Team, Angelopoulos, A.N., Chang, K.-W., Chiang, W.-L., Corbett-Davies, S., Frick, E., Le, T., Liu, S., Chen, P., Rattana, P., Ion, S., Tan, L., Thorrez, C., Tibshirani, R.J., Aryan, V., Yang, K., Zhang, W. and Zrnic, T. (2026). Agent arena: Large-scale randomized controlled trials for AI evaluation. arXiv. Available at: https://arxiv.org/abs/2612.27331v1 .

## License

MIT. See the [LICENSE](https://github.com/polarvapourer/Coin-Arena/blob/main/LICENSE).
