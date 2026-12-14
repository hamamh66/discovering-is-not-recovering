"""Extract the original UCI archives to a fresh directory. No network access."""
from pathlib import Path
import shutil,sys,subprocess,zipfile,tempfile
def prepare(source, dest):
    src,dst=Path(source).expanduser(),Path(dest).expanduser()
    tool=shutil.which('bsdtar')
    if not tool:raise RuntimeError('Install bsdtar (libarchive-tools on Linux) for the nested RAR files.')
    if dst.exists():raise FileExistsError(f'Use a new location: {dst}')
    dst.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        out=Path(tmp)/'payload'; nb=out/'N-BaIoT';nb.mkdir(parents=True)
        for filename,base in [('N-BaIoT.zip',nb),('RT-IoT2022.zip',out)]:
            with zipfile.ZipFile(src/filename) as z:
                for f in z.infolist():
                    if not (base/f.filename).resolve().is_relative_to(base.resolve()):raise ValueError(f.filename)
                    z.extract(f,base)
        archives=sorted(nb.glob('*/*.rar'))
        if len(archives)!=16:raise ValueError('Expected 16 nested RAR files in UCI 442')
        for file in archives:
            target=file.with_suffix('');target.mkdir()
            names=subprocess.check_output([tool,'-tf',str(file)],text=True).splitlines()
            if any(Path(n).name!=n or not n.endswith('.csv') for n in names):raise ValueError(file)
            subprocess.run([tool,'-xf',str(file),'-C',str(target)],check=True)
            file.unlink() # temporary copy, never the original ZIP
        if len(list(nb.glob('*/benign_traffic.csv')))!=9 or len(list(nb.glob('*/*/*.csv')))!=80:raise ValueError('Incomplete device files')
        if not (out/'RT_IOT2022').is_file():raise ValueError('Missing RT_IOT2022')
        out.rename(dst)
    return dst
if __name__=='__main__':print(prepare(sys.argv[1],sys.argv[2]))
