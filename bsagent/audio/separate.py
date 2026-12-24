"""Stem separation with Demucs (htdemucs, CPU, about 1.5-2x the song length on 3 threads)."""
import os, time

def separate(src, out, threads=4):
    import soundfile as sf, torch
    from demucs.apply import apply_model
    from demucs.pretrained import get_model
    torch.set_num_threads(threads); os.makedirs(out, exist_ok=True); t = time.time()
    x, sr = sf.read(src, dtype='float32', always_2d=True); assert sr == 44100
    wav = torch.from_numpy(x.T); ref = wav.mean(0); m, s = ref.mean(), ref.std(); model = get_model('htdemucs'); model.eval()
    with torch.no_grad(): est = apply_model(model, ((wav - m) / s)[None], shifts=0, split=True, overlap=0.15, progress=False)[0]
    for name, y in zip(model.sources, est * s + m): sf.write(f'{out}/{name}.wav', y.numpy().T, sr, subtype='FLOAT')
    print(f'stems ready in {time.time() - t:.0f}s')
