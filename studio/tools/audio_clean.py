import sys,subprocess,glob,os
sid=sys.argv[1];d=f'/home/claude/3asafeer-3mar/books/{sid}/';os.makedirs(d,exist_ok=True)
fs=sorted(glob.glob(f'/home/claude/rec/{sid}/*.mp3'),key=lambda f:int(os.path.basename(f)[:-4]))
for f in fs:
    subprocess.run(['ffmpeg','-v','error','-y','-i',f,'-af','afade=t=in:d=0.04,areverse,afade=t=in:d=0.1,areverse,loudnorm=I=-16:TP=-1.5','-ac','1','-ar','44100','-b:a','80k',d+os.path.basename(f)],check=True)
print(sid,len(fs))
