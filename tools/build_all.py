"""訳を組み立てて build_tree と out/ を作り、game_test* に置く。
build_all.py            本番の訳だけ（未訳は英語）
build_all.py --sample   未訳を日本語の見本文で埋めた表示確認用（trans_sample・build_sample・out_sample に出す。配布しない）"""
import os,shutil,subprocess,sys,json,glob,re,struct
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(R); sys.path.insert(0,'work'); sys.path.insert(0,'tools')
sys.stdout.reconfigure(encoding='utf-8')
SAMPLE='--sample' in sys.argv; X='_sample' if SAMPLE else ''
O='../_backup_original'; GD='Geneforge 5 Files'; B='build_tree' if not SAMPLE else 'build_sample'; T='out'+X
os.makedirs(f'{B}/{GD}/Scripts',exist_ok=True); os.makedirs(T,exist_ok=True)
bad=0
def run(*a):
    global bad
    r=subprocess.run([sys.executable,'-I',*a],capture_output=True); s=(r.stdout+r.stderr).decode('utf-8','replace').strip().split('\n'); print('\n'.join(s[-6:]))
    if r.returncode: print('!! 終了コード',r.returncode,a[0]); bad+=1
def J(p,d=None): return json.load(open(p,encoding='utf-8')) if os.path.exists(p) else d
def W(p,x): os.makedirs(os.path.dirname(p),exist_ok=True); json.dump(x,open(p,'w',encoding='utf-8'),ensure_ascii=False,indent=0)
TR,DA,SC='trans','trans_data','trans_scen'; EX='exe_strings.tsv'
if SAMPLE:
    TXT='これは「日本語の表示」を確かめるための見本の文です。句読点、かぎかっこ（丸かっこ）、長音ー、小さい「っ」や「ゃ」が、行の頭に来ないことを見ます。ジーンフォージのシェイパーは、12体の創造体と100枚のコインを持っています！'
    eb=lambda s:len(s.encode('euc_jp'))
    def fill(en,mx):
        n=max(3,min(len(en)*11//20,mx//2)); s=(TXT*3)[:n]
        s=s[:-1]+'。' if n>4 else s
        while eb(s)>mx: s=s[:-2]+'。'
        return s
    LIM={'print_str':79,'print_str_color':79,'print_named_str':60,'give_char_text_bubble':39,'create_text_bubble':39}
    NAME={'cr_name','it_name','ab_name','ob_name','set_name','shop'}
    G=J('ref/prev_glossary.json'); names={}
    for f in sorted(glob.glob('trans/units/*.json')):
        b=os.path.basename(f)[:-5]; out={}
        kn=J(f'trans/known.json') if f==sorted(glob.glob('trans/units/*.json'))[0] else kn
        for u in J(f):
            en,k=u['en'],u['kind']
            if k in NAME: names[en]=G.get(en) or en; continue
            if en in kn: out[str(u['n'])]=kn[en]
            elif k=='question': out[str(u['n'])]='「'+fill(en,min(120,max(12,len(en)))).rstrip('。')+'。」' if len(en)>12 else '見本の話題'
            else: out[str(u['n'])]=fill(en,LIM.get(k,254))
        W(f'trans_sample/ja/{b}__01.json',out)
    W('trans_sample/glossary.json',[{'en':a,'ja':b} for a,b in names.items() if a!=b])
    for t in (DA,SC):
        U=J(t+'/units.json'); kn=J(t+'/known.json'); W(f'sample_{t}/units.json',U)
        W(f'sample_{t}/ja/s.json',{u['id']:kn.get(u['en']) or (fill(u['en'],u['max_bytes']) if len(u['en'])>24 else '見本'+u['id'][-3:]) for u in U})
    rows=[l.split('\t') for l in open(EX,encoding='utf-8').read().split('\n') if l]
    for r in rows[1:]:
        if not r[4] and 'internal' not in r[1] and '%' not in r[3] and len(r[3])>24 and not r[3].startswith(' '): r[4]=fill(r[3],200)
    EX='out_sample/exe_sample.tsv'; open(EX,'w',encoding='utf-8',newline='\n').write(''.join('\t'.join(r)+'\n' for r in rows))
    TR='trans_sample'; DA='sample_trans_data'; SC='sample_trans_scen'
elif '--prefill' in sys.argv:   # 既訳の埋め直し。対訳チェックの直しが消えるので、ふだんは流さない
    run('tools/prefill_known.py','trans','trans/known.json')
    for t in (DA,SC):
        U=J(t+'/units.json'); kn=J(t+'/known.json',{}); W(t+'/ja/known.json',{u['id']:kn[u['en']] for u in U if u['en'] in kn})
run('tools/build_scripts.py',f'{O}/{GD}/Scripts',TR,f'{B}/{GD}/Scripts')
run('tools/scen_tool.py','build',SC,f'{O}/{GD}/aGF5ScenData.dat',f'{B}/{GD}/aGF5ScenData.dat')
if SAMPLE:   # --talk=会話ファイル:節  新規ゲームの開始直後にその会話を開く（表示確認用）
    for a in sys.argv:
        if a.startswith('--talk='):
            f,n=a[7:].split(':'); P=f'{B}/{GD}/Scripts/'
            if f!='z0pacificdlg.txt': shutil.copy(P+f,P+'z0pacificdlg.txt')
            z=open(P+'z0pacific.txt','rb').read(); k=b'beginstate START_STATE;'; assert z.count(k)==1
            m='見本のログです。'.encode('euc_jp'); L=(TXT[:39]).encode('euc_jp')
            z=z.replace(k,k+b'\r\tif (gf(9,9) == 0) {\r\t\tsf(9,9,1);\r\t\tprint_str_color("'+L+b'",2);\r\t\tprint_str("'+L+b'!!");\r\t\tgive_char_text_bubble(0,"'+m+b'");\r\t\tbegin_talk_mode('+n.encode()+b');\r\t\t}\r')
            open(P+'z0pacific.txt','wb').write(z)
# 画像: img_out の中は Geneforge 5 Files からの相対パス（Graphics Core/G170.jpg など）
for f in glob.glob('img_out/**/*.*',recursive=True):
    rel=os.path.relpath(f,'img_out'); o=f'{O}/{GD}/{rel}'
    if not os.path.exists(o): sys.exit('!! 元に無い画像 '+rel)
    if f.lower().endswith('.bmp'):
        a,b=[struct.unpack_from('<iiHH',open(x,'rb').read(34),18) for x in (f,o)]
        if a!=b: sys.exit(f'!! 画像の形式が元と違う {f} {a} {b}')
    os.makedirs(os.path.dirname(f'{B}/{GD}/{rel}'),exist_ok=True); shutil.copy(f,f'{B}/{GD}/{rel}')
run('tools/make_patch.py',O,B,T+'/jp_patch.bin')
shutil.copy(EX,T+'/geneforge5_jp_exe.tsv')
run('tools/data_tool.py','build',DA,T+'/geneforge5_jp_data.tsv')
import dialogs; dialogs.make(T+'/geneforge5_jp_dialogs.tsv')
for g in glob.glob('game_test*/geneforge5_jp'):
    for f in os.listdir(T):
        if f!='exe_sample.tsv': shutil.copy(T+'/'+f,g)
    print('配置',g)
if bad: sys.exit('!! 失敗あり')
