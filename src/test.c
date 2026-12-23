/* 試験版だけ（GF5JP_TEST）。見えない別デスクトップで動かし、利用者の画面・マウス・解像度には触れない。
 *  - 窓の名前は「GF5JP-TEST <pid>」、解像度の変更は無視する
 *  - セーブは環境変数 GF5JP_DOCS のフォルダへ
 *  - geneforge5_jp\cmd.txt の命令: shot 名前 / click x y / rclick x y / move x y / key VK [ms] / down VK / up VK /
 *    wait ms / poke 番地 値 / dshot 名前 / dclick id [通知] / dcheck id 0|1（ダイアログ）
 *  - 描いた文字は geneforge5_jp\drawn.txt（状態 モード 大きさ 範囲 行数x幅 文字）。範囲からのはみ出しは OVER
 */
static char t_dir[MAX_PATH], t_title[64], t_shot[64];
static HWND t_hwnd;
static volatile LONG t_frames, t_shotReq;
static volatile BYTE t_key[256];
static volatile int t_mx = 500, t_my = 400;
static BOOL(WINAPI *t_realSwap)(HDC);

static BOOL WINAPI f_getcur(LPPOINT p) { p->x = t_mx; p->y = t_my; return TRUE; }
static BOOL WINAPI f_s2c(HWND h, LPPOINT p) { return TRUE; } // the test cursor is kept in client coordinates
static SHORT WINAPI f_async(int v) { return t_key[v & 255] ? (SHORT)0x8000 : 0; }
static HWND WINAPI f_fore(void) { return t_hwnd; }
static LONG WINAPI f_cds(DEVMODEW *m, DWORD f)
{
    if (m) jp_log("test: ChangeDisplaySettings %lux%lux%lu ignored\n", m->dmPelsWidth, m->dmPelsHeight, m->dmBitsPerPel);
    return 0;
}
static BOOL WINAPI f_enum(LPCWSTR d, DWORD i, DEVMODEW *m)
{
    static const int W[] = {1024, 1280, 1920}, H[] = {768, 1024, 1080};
    if (i == ENUM_CURRENT_SETTINGS) i = 0;
    if (i > 2) return FALSE;
    m->dmPelsWidth = W[i], m->dmPelsHeight = H[i], m->dmBitsPerPel = 32, m->dmDisplayFrequency = 60;
    return TRUE;
}
// 利用者がほかのゲームを全画面で動かしていても（PC の解像度が下がっても）同じ大きさで試せるようにする
static int WINAPI f_metrics(int i) { return i == SM_CXSCREEN ? 2560 : i == SM_CYSCREEN ? 1080 : GetSystemMetrics(i); }
static BOOL fix_desk(HWND h, LPRECT r, BOOL k) { if (k && (!h || h == GetDesktopWindow())) SetRect(r, 0, 0, 2560, 1080); return k; }
static BOOL WINAPI f_wrect(HWND h, LPRECT r) { return fix_desk(h, r, GetWindowRect(h, r)); }
static BOOL WINAPI f_crect(HWND h, LPRECT r) { return fix_desk(h, r, GetClientRect(h, r)); }
static HWND WINAPI f_cw(DWORD ex, LPCWSTR c, LPCWSTR n, DWORD st, int x, int y, int w, int h, HWND p, HMENU m, HINSTANCE i, LPVOID l)
{
    HWND r;
    if (w > 300 && (st & WS_CAPTION) == WS_CAPTION) { // 枠つきの窓は画面より大きくできないので、枠なしにする
        RECT q = {0, 0, 0, 0};
        AdjustWindowRect(&q, st, FALSE);
        w -= q.right - q.left, h -= q.bottom - q.top, st = (st & ~(WS_OVERLAPPEDWINDOW)) | WS_POPUP;
    }
    r = CreateWindowExW(ex | WS_EX_NOACTIVATE, c, n, st, x, y, w, h, p, m, i, l);
    if (r && w > 300) t_hwnd = r;
    SetWindowTextA(r, t_title);
    jp_log("test: window '%s' %dx%d\n", t_title, w, h);
    return r;
}
static BOOL WINAPI f_title(HWND h, LPCWSTR t) { return SetWindowTextA(h, t_title); }
static HRESULT WINAPI f_folder(HWND h, int c, HANDLE t, DWORD f, LPWSTR out) { GetEnvironmentVariableW(L"GF5JP_DOCS", out, MAX_PATH); return 0; }
static HRESULT WINAPI f_loc(HWND h, int c, HANDLE t, DWORD f, void **idl) { *idl = 0; return E_FAIL; }
static HINSTANCE WINAPI f_shell(HWND h, LPCWSTR a, LPCWSTR b, LPCWSTR c, LPCWSTR d, INT s) { jp_log("test: ShellExecute %ls ignored\n", b ? b : L""); return (HINSTANCE)33; }
static int WINAPI f_msg(HWND h, LPCWSTR t, LPCWSTR c, UINT f)
{
    char u[2048]; int n = WideCharToMultiByte(CP_UTF8, 0, dlg_text(t), -1, u, sizeof u, 0, 0);
    jp_log("test: MessageBox [%s] type %x\n", n ? u : "", f);
    return IDOK;
}

/* 描いた文字の記録（my_draw_text と同じ割り付けで大きさを測る） */
static DWORD t_seen[1 << 16];
static void test_text(const char *s, const int *a)
{
    static FILE *f; static TUnit u[MAX_UNITS]; char str[0x180], line[0x400], out[0x400]; WCHAR w[0x200];
    DWORD h = 2166136261u, save; int i, n, mode, size, lines = 1, wide = 0, start = 0, brk = -1, limit, over, jp; const char *p;
    if (!s || !*s) return;
    for (p = s; *p; p++) h = (h ^ (BYTE)*p) * 16777619u;
    for (i = 0; i < 9; i++) if (i < 2 || i == 5 || i == 7) h = (h ^ (WORD)a[i]) * 16777619u;
    if (t_seen[h >> 16] == h) return;
    t_seen[h >> 16] = h;
    mode = (short)a[0], size = (short)a[1]; jp = has_japanese((const unsigned char *)s);
    if (jp) text_for_draw(s, str, sizeof str); else lstrcpynA(str, s, 0x100);
    save = *(DWORD *)VA(GF_CUR_FONT);
    size = size == 14 || size == 15 ? size : size == 16 || size == 18 ? 16 : size >= 20 && size <= 24 && !(size & 1) ? 24 : 12;
    *(DWORD *)VA(GF_CUR_FONT) = (DWORD)VA(size == 14 ? GF_FONT14 : size == 15 ? GF_FONT15 : size == 16 ? GF_FONT16 : size == 24 ? GF_FONT24 : GF_FONT12);
    if (mode == 2 && strchr(str, '|')) mode = 0;
    n = make_units((const unsigned char *)str, u, MAX_UNITS, size);
    *(DWORD *)VA(GF_CUR_FONT) = save;
    if (!n) return;
    limit = a[7] - a[5] - 6;
    if (mode) wide = u[n - 1].x + u[n - 1].w;
    else for (i = 0; i <= n; i++) {
        int forced = i < n && u[i].ch == '|', ov = i < n && i > start && u[i].x + u[i].w - u[start].x > limit && (limit >= 3 * size || brk > start);
        if (i == n || forced || ov) {
            int e = ov && !forced && brk > start ? brk : i;
            if (e > start) wide = max(wide, u[e - 1].x + u[e - 1].w - u[start].x);
            if (i == n) break;
            for (start = e; start < n && (u[start].ch == ' ' || u[start].ch == '|'); start++);
            lines++; brk = -1; i = start; if (i >= n) break;
        }
        if (i < n && u[i].brk && i > start && (limit >= 3 * size || u[i - 1].ch == ' ')) brk = i;
    }
    // mode 0 often gets a rectangle without a real bottom: lines are only reported
    over = mode ? wide > a[7] - a[5] : (a[6] + 2 + lines * (size + 1 + (jp ? g_lineGap : 0)) > a[8] + 4);
    MultiByteToWideChar(GAME_CP, 0, str, -1, w, 0x200);
    i = WideCharToMultiByte(CP_UTF8, 0, w, -1, out, sizeof out, 0, 0);
    if (!i) return;
    for (i = 0; out[i]; i++) if (out[i] == '\n' || out[i] == '\r' || out[i] == '\t') out[i] = '|';
    sprintf(line, "%s\\drawn.txt", t_dir);
    if (!f) f = fopen(line, "ab");
    if (f) { fprintf(f, "%s%s\tm%d\ts%d\t%d,%d,%d,%d\t%dx%d\t%s\n", over ? "OVER" : "ok", strlen(s) > 255 ? "+LONG" : "", mode, size, a[5], a[6], a[7], a[8], lines, wide, out); fflush(f); }
}

static void write_bmp(const BYTE *bits, int w, int h, const char *name)
{
    BITMAPINFOHEADER bh = {40}; BITMAPFILEHEADER fh = {0}; FILE *f; char p[MAX_PATH]; int sz = ((w * 3 + 3) & ~3) * h;
    bh.biWidth = w; bh.biHeight = h; bh.biPlanes = 1; bh.biBitCount = 24;
    sprintf(p, "%s\\capture", t_dir); CreateDirectoryA(p, 0); sprintf(p, "%s\\capture\\%s.bmp", t_dir, name);
    if (!(f = fopen(p, "wb"))) return;
    fh.bfType = 0x4d42; fh.bfOffBits = 54; fh.bfSize = 54 + sz; fwrite(&fh, 14, 1, f); fwrite(&bh, 40, 1, f); fwrite(bits, 1, sz, f); fclose(f);
}
static BOOL WINAPI f_swap(HDC dc) // ゲームの描画スレッドで、表示の直前に画面を読む
{
    if (t_shotReq) {
        RECT r; BYTE *b; GLint al, rl; HWND w = WindowFromDC(dc);
        GetClientRect(w ? w : t_hwnd, &r);
        b = (BYTE *)malloc(((r.right * 3 + 3) & ~3) * r.bottom + 4);
        glGetIntegerv(GL_PACK_ALIGNMENT, &al); glGetIntegerv(0x0D02, &rl);
        glPixelStorei(GL_PACK_ALIGNMENT, 4); glPixelStorei(0x0D02, 0);
        glReadPixels(0, 0, r.right, r.bottom, 0x80E0, GL_UNSIGNED_BYTE, b);
        glPixelStorei(GL_PACK_ALIGNMENT, al); glPixelStorei(0x0D02, rl);
        write_bmp(b, r.right, r.bottom, t_shot); free(b);
        InterlockedExchange(&t_shotReq, 0);
    }
    InterlockedIncrement(&t_frames);
    return t_realSwap(dc);
}
static HWND t_dlgw;
static BOOL CALLBACK ew(HWND h, LPARAM l) { DWORD p; char c[40]; GetWindowThreadProcessId(h, &p); GetClassNameA(h, c, 40); if (p == GetCurrentProcessId() && !strcmp(c, "#32770") && IsWindowVisible(h)) t_dlgw = h; return TRUE; }
static void dlg_shot(const char *name)
{
    RECT r; HDC s = GetDC(0), m = CreateCompatibleDC(s); HBITMAP bm; BITMAPINFO bi = {0}; void *bits; int w, h;
    GetWindowRect(t_dlgw, &r); w = r.right - r.left, h = r.bottom - r.top;
    bi.bmiHeader.biSize = 40; bi.bmiHeader.biWidth = w; bi.bmiHeader.biHeight = h; bi.bmiHeader.biPlanes = 1; bi.bmiHeader.biBitCount = 24;
    bm = CreateDIBSection(m, &bi, 0, &bits, 0, 0); SelectObject(m, bm); PrintWindow(t_dlgw, m, 0); GdiFlush();
    write_bmp((BYTE *)bits, w, h, name); DeleteDC(m); DeleteObject(bm); ReleaseDC(0, s);
}
static void send_key(int v, int up) { UINT sc = MapVirtualKeyA(v, 0); t_key[v & 255] = !up; PostMessageW(t_hwnd, up ? WM_KEYUP : WM_KEYDOWN, v, 1 | sc << 16 | (up ? 0xC0000000 : 0)); }
static DWORD WINAPI t_thread(LPVOID d)
{
    char p[MAX_PATH], q[MAX_PATH], l[300];
    sprintf(p, "%s\\cmd.txt", t_dir); sprintf(q, "%s\\cmd.done", t_dir);
    for (;;) {
        FILE *f; Sleep(30);
        if (GetFileAttributesA(p) == INVALID_FILE_ATTRIBUTES || !(f = fopen(p, "r"))) continue;
        while (fgets(l, sizeof l, f)) {
            char c[32] = "", a[128] = ""; int n = 0, b, i; LPARAM lp; sscanf(l, "%31s %127s %d", c, a, &n);
            if (!strcmp(c, "shot")) { strncpy(t_shot, a, 63); InterlockedExchange(&t_shotReq, 1); for (i = 0; i < 300 && t_shotReq; i++) Sleep(10); if (t_shotReq) { t_shotReq = 0; jp_log("test: no frame for %s\n", a); } }
            else if (!strcmp(c, "move")) { t_mx = atoi(a), t_my = n; PostMessageW(t_hwnd, WM_MOUSEMOVE, 0, MAKELPARAM(t_mx, t_my)); Sleep(60); }
            else if (!strcmp(c, "click") || !strcmp(c, "rclick")) {
                b = c[0] == 'r'; t_mx = atoi(a), t_my = n, lp = MAKELPARAM(t_mx, t_my);
                PostMessageW(t_hwnd, WM_MOUSEMOVE, 0, lp); Sleep(90);
                t_key[1 + b] = 1; PostMessageW(t_hwnd, b ? WM_RBUTTONDOWN : WM_LBUTTONDOWN, 1 + b, lp); Sleep(110);
                t_key[1 + b] = 0; PostMessageW(t_hwnd, b ? WM_RBUTTONUP : WM_LBUTTONUP, 0, lp); Sleep(90);
            }
            else if (!strcmp(c, "key")) { int v = strtol(a, 0, 0) & 255; send_key(v, 0); Sleep(n ? n : 110); send_key(v, 1); Sleep(90); }
            else if (!strcmp(c, "down")) send_key(strtol(a, 0, 0) & 255, 0);
            else if (!strcmp(c, "up")) send_key(strtol(a, 0, 0) & 255, 1);
            else if (!strcmp(c, "poke")) *(short *)VA(strtoul(a, 0, 0)) = (short)n;
            else if (!strcmp(c, "peek")) jp_log("peek %s = %d\n", a, *(short *)VA(strtoul(a, 0, 0)));
            else if (!strcmp(c, "wait")) Sleep(atoi(a));
            else if (c[0] == 'd') {
                t_dlgw = 0; EnumWindows(ew, 0);
                { HDESK dk = GetThreadDesktop(GetCurrentThreadId()); if (!t_dlgw) EnumDesktopWindows(dk, ew, 0); }
                if (!t_dlgw) jp_log("test: no dialog\n");
                else if (!strcmp(c, "dshot")) dlg_shot(a);
                else if (!strcmp(c, "dclick")) PostMessageA(t_dlgw, WM_COMMAND, atoi(a), 0);
                else if (!strcmp(c, "dcheck")) CheckDlgButton(t_dlgw, atoi(a), n);
                else if (!strcmp(c, "dsel")) SendDlgItemMessageA(t_dlgw, atoi(a), LB_SETCURSEL, n, 0);
            }
        }
        fclose(f); DeleteFileA(p); if ((f = fopen(q, "w"))) { fprintf(f, "%ld", t_frames); fclose(f); }
    }
}
static LONG WINAPI t_veh(EXCEPTION_POINTERS *e)
{
    static int n; DWORD c = e->ExceptionRecord->ExceptionCode, *sp = (DWORD *)e->ContextRecord->Esp; int i;
    if ((c == 0xC0000005 || c == 0xC0000094) && n++ < 5) {
        jp_log("EXC %lx at %lx (exe %lx)\n", c, e->ContextRecord->Eip, e->ContextRecord->Eip - (DWORD)g_base + 0x400000);
        for (i = 0; i < 300; i++) if (!IsBadReadPtr(sp + i, 4) && sp[i] > (DWORD)g_base + 0x1000 && sp[i] < (DWORD)g_base + 0x16e000) jp_log("  sp+%x %lx\n", i * 4, sp[i] - (DWORD)g_base + 0x400000);
    }
    return EXCEPTION_CONTINUE_SEARCH;
}
static void test_init(const char *dir)
{
    strcpy(t_dir, dir); sprintf(t_title, "GF5JP-TEST %lu", GetCurrentProcessId());
    AddVectoredExceptionHandler(1, t_veh);
    patch_iat("user32.dll", "ChangeDisplaySettingsW", f_cds);
    patch_iat("user32.dll", "EnumDisplaySettingsW", f_enum);
    patch_iat("user32.dll", "CreateWindowExW", f_cw);
    patch_iat("user32.dll", "GetSystemMetrics", f_metrics);
    patch_iat("user32.dll", "GetWindowRect", f_wrect);
    patch_iat("user32.dll", "GetClientRect", f_crect);
    patch_iat("user32.dll", "SetWindowTextW", f_title);
    patch_iat("user32.dll", "GetCursorPos", f_getcur);
    patch_iat("user32.dll", "ScreenToClient", f_s2c);
    patch_iat("user32.dll", "GetAsyncKeyState", f_async);
    patch_iat("user32.dll", "GetForegroundWindow", f_fore);
    patch_iat("shell32.dll", "ShellExecuteW", f_shell);
    t_realSwap = (BOOL(WINAPI *)(HDC))patch_iat("gdi32.dll", "SwapBuffers", f_swap);
    if (GetEnvironmentVariableW(L"GF5JP_DOCS", 0, 0)) { patch_iat("shell32.dll", "SHGetFolderPathW", f_folder); patch_iat("shell32.dll", "SHGetFolderLocation", f_loc); }
    CreateThread(0, 0, t_thread, 0, 0, 0);
}
