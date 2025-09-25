**Dependencies**
```bash
pip3 install pandas numpy plotly
```

**How to Run:**
```bash
python3 temp.py
```
- Or run it in PyCharm

**Design Choices:**

EEG vs ECG scaling

- EEG signals are small (tens–hundreds of µV), while ECG signals are much larger (thousands of µV, ~mV). To keep EEG readable:

- EEG is shown in µV in the top panel.

- ECG is converted to mV and plotted in the bottom panel, together with the CM (common mode) reference in µV.

Normalization option
- A --normalize flag lets users view all channels as z-scores, making it easy to compare shapes across signals regardless of amplitude.

Downsampling
- A --downsample flag reduces the number of points (e.g., keep every 4th sample) for faster rendering on large files.

Interactivity
- Plotly provides pan, zoom, and a range slider. Quick buttons (EEG Only, ECG+CM Only, Show All) make it easy to focus on specific signals.

Chat GPT was used to assist in debugging the code.

Link to Video: https://drive.google.com/drive/folders/1Me2ikpKPS9xlylnqNKVQVR1_tmr3K2Fx?usp=sharing
