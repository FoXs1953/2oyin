# usage: python3 asr.py <model dir or name, e.g. small> voice/take.mp3 ...  -> <file>.asr.json (Kazakh, word timestamps)
import sys, json, subprocess, numpy as np
from faster_whisper import WhisperModel
model = WhisperModel(sys.argv[1], device='cpu', compute_type='int8')
for path in sys.argv[2:]:
    pcm = subprocess.run(['ffmpeg','-loglevel','error','-i',path,'-ac','1','-ar','16000','-f','f32le','-'], capture_output=True, check=True).stdout
    audio = np.frombuffer(pcm, dtype=np.float32)
    segs, info = model.transcribe(audio, language='kk', word_timestamps=True, beam_size=5, vad_filter=False,
                                  initial_prompt='2oiyn сайты жаңарды. Себет, ойындар, WhatsApp, хабарлама, теңге.')
    out = []
    print('==', path, round(info.duration, 2))
    for s in segs:
        print(f'[{s.start:6.2f}-{s.end:6.2f}] {s.text.strip()}')
        out.append({'start': s.start, 'end': s.end, 'text': s.text, 'words': [{'w': w.word, 's': w.start, 'e': w.end} for w in s.words]})
    json.dump(out, open(path + '.asr.json', 'w'), ensure_ascii=False, indent=1)
