"""用本机 Chrome（无头、静音）的 WebGL 渲 gl-transitions 的预览，不花钱。
用法：python -X utf8 tools/render_gl.py [--force] [卡号 ...]
要装：playwright（用本机 Chrome）、ffmpeg。配方在 data/gl_recipes.json：卡号 → {"glsl": "Cube", "duration": 0.9, "params": {...}, "poster_p": 0.5}（poster_p = 封面取转场进行到几成的那一帧，默认 0.5）。
着色器源文件在 tools/gl/<名字>.glsl（来自 github.com/gl-transitions/gl-transitions，各文件头写着作者和许可证：都是 MIT，只有 InvertedPageCurl 是 BSD 3 Clause，文件头的版权声明要留着）。
做法：把素材 a、b 各抽成一串帧图 → 网页里按 gl-transitions 的标准写法（progress / getFromColor / getToColor）逐帧画 → 截画布 → 压成 mp4。
时间线：A 播 1.8 秒，转场 duration 秒（两段都在动），B 播 1.8 秒。
"""
import base64, json, re, subprocess, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
CLIPS = ROOT / "research" / "src" / "clips"
MEDIA = ROOT / "site" / "media"
W, H, FPS, HOLD = 640, 360, 24, 1.8

PAGE = """<canvas id=c width=%d height=%d></canvas><script>
const gl=document.getElementById('c').getContext('webgl',{preserveDrawingBuffer:true});
let prog,texA,texB;
function tex(){const t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);
 for(const k of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,k,gl.CLAMP_TO_EDGE);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);return t}
window.setup=(body)=>{
 const vs=gl.createShader(gl.VERTEX_SHADER);gl.shaderSource(vs,'attribute vec2 p;varying vec2 uv;void main(){uv=p*0.5+0.5;gl_Position=vec4(p,0.,1.);}');gl.compileShader(vs);
 const fs=gl.createShader(gl.FRAGMENT_SHADER);
 gl.shaderSource(fs,'precision highp float;varying vec2 uv;uniform float progress,ratio;uniform sampler2D from,to;'+
  'vec4 getFromColor(vec2 q){return texture2D(from,q);}vec4 getToColor(vec2 q){return texture2D(to,q);}\\n'+body+'\\nvoid main(){gl_FragColor=transition(uv);}');
 gl.compileShader(fs);if(!gl.getShaderParameter(fs,gl.COMPILE_STATUS))return gl.getShaderInfoLog(fs);
 prog=gl.createProgram();gl.attachShader(prog,vs);gl.attachShader(prog,fs);gl.linkProgram(prog);gl.useProgram(prog);
 const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW);
 const l=gl.getAttribLocation(prog,'p');gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,2,gl.FLOAT,false,0,0);
 gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);texA=tex();texB=tex();
 gl.uniform1f(gl.getUniformLocation(prog,'ratio'),%f);gl.uniform1i(gl.getUniformLocation(prog,'from'),0);gl.uniform1i(gl.getUniformLocation(prog,'to'),1);return 'ok'};
const load=s=>new Promise(r=>{const i=new Image();i.onload=()=>r(i);i.src=s});
window.draw=async(a,b,p)=>{const [ia,ib]=await Promise.all([load(a),load(b)]);
 gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,texA);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,ia);
 gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,texB);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,ib);
 gl.uniform1f(gl.getUniformLocation(prog,'progress'),p);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);return document.getElementById('c').toDataURL('image/jpeg',0.93)};
</script>""" % (W, H, W / H)


def body(src, params):
    """把 `uniform float x; // = 0.4` 这种带默认值的参数改成普通变量（值可被配方里的 params 覆盖）。"""
    def rep(m):
        typ, name, val = m.group(1), m.group(2), (m.group(3) or "").strip()
        val = str(params.get(name, val))
        if typ == "float" and re.fullmatch(r"-?\d+", val): val += ".0"
        return f"{typ} {name} = {val};"
    return re.sub(r"uniform\s+(\w+)\s+(\w+)\s*;\s*//\s*=\s*([^\n]*)", rep, src)


def frames(clip, td):
    d = Path(td) / clip; d.mkdir()
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(CLIPS / f"{clip}.mp4"), "-q:v", "3", str(d / "%03d.jpg")], check=True)
    return ["data:image/jpeg;base64," + base64.b64encode(p.read_bytes()).decode() for p in sorted(d.glob("*.jpg"))]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    force = "--force" in sys.argv
    want = [a for a in sys.argv[1:] if not a.startswith("--")]
    rec = {k: v for k, v in json.loads((ROOT / "data" / "gl_recipes.json").read_text(encoding="utf-8")).items() if not k.startswith("_")}
    with tempfile.TemporaryDirectory() as td, sync_playwright() as pw:
        A, B = frames("a", td), frames("b", td)
        browser = pw.chromium.launch(channel="chrome", args=["--mute-audio", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        for sid in want or rec:
            r, out = rec[sid], MEDIA / f"{sid}.mp4"
            if out.exists() and not force: continue
            page = browser.new_page(); page.set_content(PAGE)
            msg = page.evaluate("b => setup(b)", body((ROOT / "tools" / "gl" / f"{r['glsl']}.glsl").read_text(encoding="utf-8"), r.get("params", {})))
            if msg != "ok":
                print(f"× {sid}: 着色器编译失败 {msg[:300]}"); page.close(); continue
            dur = r.get("duration", 0.9); nh, nt = int(HOLD * FPS), int(dur * FPS)
            fd = Path(td) / sid; fd.mkdir()
            for i in range(nh + nt + nh):
                p = min(max((i - nh) / nt, 0), 1)
                ia = A[min(i, len(A) - 1)]                      # A 从头播
                ib = B[max(0, min(i - nh, len(B) - 1))]         # B 从转场开始播
                url = page.evaluate("([a,b,p]) => draw(a,b,p)", [ia, ib, p])
                (fd / f"{i:04d}.jpg").write_bytes(base64.b64decode(url.split(",", 1)[1]))
            page.close()
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(FPS), "-i", str(fd / "%04d.jpg"), "-an",
                            "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "25", "-preset", "slow", "-movflags", "+faststart", str(out)], check=True)
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(fd / f"{nh + int(nt * r.get('poster_p', 0.5)):04d}.jpg"), "-q:v", "4", str(MEDIA / f"{sid}.jpg")], check=True)
            print(f"✓ {sid}  {out.stat().st_size // 1024} KB")
        browser.close()


if __name__ == "__main__":
    main()
