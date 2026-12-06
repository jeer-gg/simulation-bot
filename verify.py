import json,subprocess
from pathlib import Path
race=json.load(open('race.json')); n=len(race['frames'])
assert len(list(Path('frames').glob('frame_*.png')))==n,'Incomplete Blender render'
p=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json','simulation.mp4']))
v=next(x for x in p['streams'] if x['codec_type']=='video')
assert (v['width'],v['height'])==(540,960)
assert int(v['nb_frames'])==n
assert abs(float(p['format']['duration'])-race['duration'])<.1
print('Video verified:',n,'frames')
