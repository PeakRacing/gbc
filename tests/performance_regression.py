"""Differential core validation against immutable pre-optimization sources."""
import argparse, os, re, shutil, subprocess, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
BASE = '86195571fac4fea3301758bcc92a5a14e6960172'
p = argparse.ArgumentParser()
p.add_argument('--cc', default=None, help='C compiler (CC environment or PATH gcc by default)')
p.add_argument('--base', default=BASE, help='immutable reference Git revision')
p.add_argument('--reference-dir', type=Path, help='exported reference repository root, for source archives/shallow clones')
p.add_argument('--render-matrix', action='store_true')
a = p.parse_args()
compiler = a.cc or os.environ.get('CC') or shutil.which('gcc')
if not compiler and Path('D:/msys64/mingw64/bin/gcc.exe').is_file():
    compiler = 'D:/msys64/mingw64/bin/gcc.exe'
if not compiler or not (shutil.which(compiler) or Path(compiler).is_file()):
    p.error('C compiler unavailable; supply --cc /path/to/gcc or set CC')
a.cc = compiler
if a.reference_dir:
    if not (a.reference_dir/'src/gbc_ppu.c').is_file():
        p.error('--reference-dir must contain src/gbc_ppu.c from the documented baseline')
else:
    try:
        subprocess.run(['git','-C',str(ROOT),'cat-file','-e',a.base+':src/gbc_ppu.c'],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.CalledProcessError):
        p.error('reference revision unavailable; fetch the documented baseline or supply --reference-dir')
env = dict(os.environ); env['PATH'] = str(Path(a.cc).parent)+os.pathsep+env['PATH']
with tempfile.TemporaryDirectory(prefix='gbc-differential-', ignore_cleanup_errors=True) as d:
    work = Path(d)
    hooks = work/'hooks.c'
    hooks.write_text('#include "gbc.h"\n'+(ROOT/'port/gbc_fs_impl.h').read_text(encoding='utf-8')
                     .replace('GBC_WEAK ', '').replace('#pragma once','')+'\n')
    render_units = [('gbc_timer',['reset','step','write_div','write_tac']),
                    ('gbc_ppu',['color','reset','step','render_scanline','update_lyc'])]
    cases = [('port','performance_regression.c',render_units, []),
                               ('sound_port','apu_performance_regression.c',
                                [('gbc_apu',['reset','read','write','step'])], [])]
    if a.render_matrix:
        for depth, swap in [(16, 1), (32, 0)]:
            cases.append(('feature_port', 'performance_regression.c', render_units,
                          ['GBC_ENABLE_SAVE_STATE=0', 'GBC_ENABLE_BOOT_ROM=1',
                           'GBC_COLOR_DEPTH='+str(depth), 'GBC_COLOR_SWAP='+str(swap)]))
    for config in ('port', 'sound_port'):
        for bound in (8, 64, 252):
            cases.append((config, 'halt_batch_test.c', [('gbc', ['step'])], ['GBC_HALT_BATCH_CYCLES='+str(bound)]))
    for config, test, units, defines in cases:
        print('Differential configuration:', config, defines, flush=True)
        flags = ['-std=c11','-O2','-I'+str(ROOT/'inc'),'-I'+str(ROOT/'tests'/config)]+['-D'+x for x in defines]
        objects=[]
        for unit, names in units:
            original = ((a.reference_dir/'src'/(unit+'.c')).read_text(encoding='utf-8') if a.reference_dir else
                        subprocess.check_output(['git','-C',str(ROOT),'show',a.base+':src/'+unit+'.c']).decode('utf-8'))
            if unit == 'gbc':
                original = '#include \"gbc.h\"\n' + original[original.index('uint8_t gbc_step('):original.index('int gbc_set_model(')]
            if unit == 'gbc_apu':
                lines=original.splitlines(True); patch=(ROOT/'tests/reference_nr52_silence.patch').read_text().splitlines(True)
                output=[]; cursor=0; i=2
                while i<len(patch):
                    start=int(re.match(r'@@ -(\d+)',patch[i]).group(1))-1
                    output+=lines[cursor:start];cursor=start;i+=1
                    while i<len(patch) and not patch[i].startswith('@@'):
                        line=patch[i];i+=1
                        if line[0] in ' -': assert lines[cursor]==line[1:];cursor+=1
                        if line[0] in ' +': output.append(line[1:])
                original=''.join(output+lines[cursor:])
            ref=work/(unit+'.c');ref.write_text(original,encoding='utf-8');obj=work/(unit+'.o')
            rename=['-D'+unit+'_'+n+'=reference_'+(unit[4:]+'_' if unit != 'gbc' else 'gbc_')+n for n in names]
            subprocess.run([a.cc,*flags,*rename,'-c',str(ref),'-o',str(obj)],env=env,check=True)
            objects.append(obj)
        exe=work/(config+'.exe')
        args=[*flags,*map(str,sorted((ROOT/'src').glob('*.c'))),str(ROOT/'tests'/test),str(hooks),*map(str,objects),'-o',str(exe)]
        rsp=work/'compile.rsp';rsp.write_text('\n'.join('"'+s.replace('\\','/')+'"' for s in args))
        subprocess.run([a.cc,'@'+str(rsp)],env=env,check=True)
        subprocess.run([str(exe)],env=env,cwd=work,check=True,timeout=120)
if work.exists():
    print('Warning: temporary files remain locked by the host:', work)
