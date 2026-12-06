"""Send generated media to a configured Telegram chat; never log credentials."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

LIMIT = 49_000_000

def send(method, fields, file=None):
    token = os.environ.get('TELEGRAM_BOT_TOKEN', '').strip()
    chat = os.environ.get('TELEGRAM_CHAT_ID', '').strip()
    if not token or not chat:
        raise RuntimeError('Configure TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in repository secrets')
    # URL passed through stdin, not command-line arguments or logs.
    config = 'url = '+json.dumps(f'https://api.telegram.org/bot{token}/{method}')+'\n'
    args = ['curl', '--silent', '--max-time', '180', '--connect-timeout', '15', '--config', '-', '--request', 'POST', '--form-string', f'chat_id={chat}']
    for key, value in fields.items():
        args.extend(['--form-string', f'{key}={value}'])
    if file:
        key, path = file
        args.extend(['--form', f'{key}=@{path}'])
    for attempt in range(3):
        result = subprocess.run(args, input=config, text=True, capture_output=True)
        if result.returncode:
            # An ambiguous transport failure may already have delivered the message.
            raise RuntimeError('Telegram transport failed; check chat before rerunning')
        try:
            data = json.loads(result.stdout)
        except ValueError:
            raise RuntimeError('Telegram returned invalid response') from None
        if data.get('ok'):
            print(f'Telegram: {method} delivered successfully')
            return
        code = data.get('error_code', 0)
        if code == 429 and attempt < 2:
            time.sleep(min(60, max(1, int(data.get('parameters', {}).get('retry_after', 5)))))
            continue
        raise RuntimeError(f'Telegram rejected {method} (code {code}); check bot/chat permissions or file size')

def deliver(path, caption):
    path = Path(path)
    if not path.is_file() or not path.stat().st_size:
        raise RuntimeError('Media file missing or empty')
    if path.suffix.lower() == '.png':
        send('sendPhoto', {'caption': caption}, ('photo', path))
        return
    if path.stat().st_size <= LIMIT:
        send('sendVideo', {'caption': caption, 'supports_streaming': 'true'}, ('video', path))
        return
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp)/'telegram.mp4'
        duration = float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',str(path)], text=True))
        bitrate = int(42_000_000*8/duration/1000)-128
        if bitrate < 100:
            raise RuntimeError('Video too long for Telegram; original retained as artifact')
        subprocess.run(['ffmpeg','-v','error','-y','-i',str(path),'-c:v','libx264','-b:v',f'{bitrate}k','-maxrate',f'{bitrate}k','-bufsize',f'{bitrate}k','-c:a','aac','-b:a','96k','-pix_fmt','yuv420p','-movflags','+faststart',str(output)],check=True)
        if output.stat().st_size > LIMIT:
            raise RuntimeError('Compressed video still exceeds Telegram limit; original retained')
        send('sendVideo', {'caption': caption+' (copia comprimida)', 'supports_streaming': 'true'}, ('video', output))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('path', nargs='?')
    parser.add_argument('--caption', default='Simulation Bot')
    args=parser.parse_args()
    link=os.environ.get('GITHUB_SERVER_URL','https://github.com')+'/'+os.environ.get('GITHUB_REPOSITORY','')+'/actions/runs/'+os.environ.get('GITHUB_RUN_ID','')
    caption=(args.caption+'\n'+link)[:1000]
    try:
        if args.path: deliver(args.path,caption)
        else: send('sendMessage', {'text':caption})
    except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as exc:
        print('Telegram delivery failed: '+str(exc) if isinstance(exc, RuntimeError) else 'Telegram delivery failed: local media or process error')
        raise SystemExit(1) from None
if __name__=='__main__': main()
