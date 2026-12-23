"""matte.py A B ...: RobustVideoMatting on the KEY exposure -> clean/<n>_m.mp4 (gray, 1080x1920)"""
import subprocess,sys,numpy as np,torch
dev='mps'; m=torch.hub.load('PeterL1n/RobustVideoMatting','resnet50',trust_repo=True).eval().to(dev)
for n in sys.argv[1:]:
    W,H=1080,1920
    rd=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-i',f'clean/{n}_key.mp4','-vf',f'scale={W}:{H}:flags=area','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE,bufsize=W*H*12)
    wr=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-preset','veryfast','-crf','8','-pix_fmt','yuv420p',f'clean/{n}_m.mp4'],stdin=subprocess.PIPE)
    rec=[None]*4; k=0; first=None
    with torch.no_grad():
        while True:
            b=rd.stdout.read(W*H*3)
            if len(b)<W*H*3: break
            s=torch.from_numpy(np.frombuffer(b,np.uint8).reshape(H,W,3).copy()).to(dev).permute(2,0,1)[None].float()/255
            if k==0:
                for _ in range(6): _,_,*rec=m(s,*rec,downsample_ratio=.4)      # settle the recurrent state on frame 0
            _,p,*rec=m(s,*rec,downsample_ratio=.4); wr.stdin.write((p[0,0].clamp(0,1)*255).round().byte().cpu().numpy().tobytes()); k+=1
    wr.stdin.close(); wr.wait(); print(n,k,flush=True)
