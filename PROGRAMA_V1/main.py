# -*- coding: utf-8 -*-
"""SUTIL · Padrões sutis (MCR Leve) — item 16. Programa do Windows (janela própria) na base comum _NUCLEO_ROBOS.
Escrito por Claude em 20/11/2026 (infraestrutura), seguindo o desenho V2 (TELAS_V2\\NAVEGACAO.md e o documento de desenvolvimento).
Uso:  SUTIL.bat   |   python main.py --sem-janela   (só o servidor, para testes: http://127.0.0.1:47881/)"""
"""Moldura Windows para a janela principal. Mantém cliente, eventos e menu do sistema."""
def janela_desktop(app):
    import sys
    if sys.platform != "win32":
        return app
    if hasattr(app, "winfo_id"):
        def attach():
            import ctypes as c
            root = c.windll.user32.GetAncestor(app.winfo_id(), 2)
            if root:
                _moldura_windows(root, app)
        app.bind("<Map>", lambda e: attach() if e.widget is app else None, add="+")
        app.after(60, attach)
    elif hasattr(app.events, "before_show"):
        def attach():
            if hasattr(app.native, "Handle"):
                _moldura_windows(int(app.native.Handle.ToInt64()), app)
        app.events.before_show += attach
    return app


def _moldura_windows(hwnd, owner):
    import ctypes as c
    from ctypes import wintypes as w
    import logging
    if getattr(owner, "_desktop_frame_hwnd", None) == hwnd:
        return
    u, g, cc = (c.WinDLL(x) for x in ("user32", "gdi32", "comctl32"))
    ptr, num, uint, rect = c.c_void_p, c.c_ssize_t, c.c_size_t, w.RECT
    callback = c.WINFUNCTYPE(num, ptr, w.UINT, uint, num, uint, uint)
    def api(lib, name, out, *types):
        fn = getattr(lib, name)
        fn.restype, fn.argtypes = out, types
        return fn
    forward = api(cc, "DefSubclassProc", num, ptr, w.UINT, uint, num)
    install = api(cc, "SetWindowSubclass", w.BOOL, ptr, callback, uint, uint)
    remove = api(cc, "RemoveWindowSubclass", w.BOOL, ptr, callback, uint)
    region = api(u, "SetWindowRgn", c.c_int, ptr, ptr, w.BOOL)
    rounded = api(g, "CreateRoundRectRgn", ptr, *([c.c_int] * 6))
    box = api(g, "CreateRectRgn", ptr, *([c.c_int] * 4))
    union = api(g, "CombineRgn", c.c_int, ptr, ptr, ptr, c.c_int)
    delete = api(g, "DeleteObject", w.BOOL, ptr)
    zoom = api(u, "IsZoomed", w.BOOL, ptr)
    iconic = api(u, "IsIconic", w.BOOL, ptr)
    bounds = api(u, "GetWindowRect", w.BOOL, ptr, c.POINTER(rect))
    dc_for = api(u, "GetWindowDC", ptr, ptr)
    release = api(u, "ReleaseDC", c.c_int, ptr, ptr)
    paint = api(u, "FillRect", c.c_int, ptr, c.POINTER(rect), ptr)
    brush = api(g, "CreateSolidBrush", ptr, w.DWORD)
    font = api(g, "GetStockObject", ptr, c.c_int)
    select = api(g, "SelectObject", ptr, ptr, ptr)
    text = api(u, "DrawTextW", c.c_int, ptr, w.LPCWSTR, c.c_int, c.POINTER(rect), w.UINT)
    color = api(g, "SetTextColor", w.DWORD, ptr, w.DWORD)
    mode = api(g, "SetBkMode", c.c_int, ptr, c.c_int)
    title = api(u, "GetWindowTextW", c.c_int, ptr, w.LPWSTR, c.c_int)
    post = api(u, "PostMessageW", w.BOOL, ptr, w.UINT, uint, num)
    style = api(u, "GetWindowLongW", w.LONG, ptr, c.c_int)
    position = api(u, "SetWindowPos", w.BOOL, ptr, ptr, *([c.c_int] * 5))
    dpi = api(u, "GetDpiForWindow", w.UINT, ptr) if hasattr(u, "GetDpiForWindow") else lambda h: 96
    adjust = api(u, "AdjustWindowRectExForDpi", w.BOOL, c.POINTER(rect), w.DWORD, w.BOOL, w.DWORD, w.UINT) if hasattr(u, "AdjustWindowRectExForDpi") else None
    classic = api(u, "AdjustWindowRectEx", w.BOOL, c.POINTER(rect), w.DWORD, w.BOOL, w.DWORD)
    last = None

    def frame(h, msg, wp, lp, ident, data):
        nonlocal last
        try:
            if msg == 0x82:  # WM_NCDESTROY
                remove(h, proc, ident)
            elif msg in (0x83, 5, 0x85, 0x86, 0x84, 0xa1, 0xae, 0xaf):
                flags = style(h, -16)
                if flags & 0xc00000 != 0xc00000 or iconic(h) or u.GetMenu(w.HWND(h)):
                    return forward(h, msg, wp, lp)
                scale = (dpi(h) or 96) / 96
                full = bool(zoom(h))
                edge = round((8 if full else 3) * scale)
                bar, button, radius = round(27*scale), round(42*scale), round(14*scale)
                # Preserve native client margins. WinForms uses these to recover RestoreBounds.
                if not full:
                    margins = rect()
                    args = (c.byref(margins), flags, False, style(h, -20))
                    valid = adjust(*args, dpi(h) or 96) if adjust else classic(*args)
                    if valid and margins.right > 0 and -margins.top > margins.right:
                        edge = margins.right
                        bar = -margins.top - edge
                if msg == 0x83 and lp:  # WM_NCCALCSIZE
                    r = c.cast(lp, c.POINTER(rect)).contents
                    r.left += edge
                    r.right -= edge
                    r.top += edge + bar
                    r.bottom -= edge
                    return 0
                r = rect()
                bounds(h, c.byref(r))
                width, height = r.right-r.left, r.bottom-r.top
                if msg == 5 and width > 60 and height > 60:
                    key = (width, height, full, radius)
                    if last != key:
                        last = key
                        if full:
                            region(h, None, True)
                        else:
                            top = rounded(0, 0, width+1, height+1, radius*2, radius*2)
                            bottom = box(0, radius, width, height)
                            if top and bottom and union(top, top, bottom, 2) and region(h, top, True):
                                top = None  # Windows owns the region after success.
                            if top:
                                delete(top)
                            if bottom:
                                delete(bottom)
                elif msg in (0x85, 0x86, 0xae, 0xaf):
                    dc = dc_for(h)
                    if dc:
                        bg = brush(0x261a10)
                        old = select(dc, font(17))
                        try:
                            for band in ((0,0,width,edge+bar),(0,edge+bar,edge,height),
                                         (width-edge,edge+bar,width,height),(edge,height-edge,width-edge,height)):
                                paint(dc, c.byref(rect(*band)), bg)
                            mode(dc, 1)
                            color(dc, 0xefe5da)
                            caption = c.create_unicode_buffer(300)
                            title(h, caption, len(caption))
                            right = width-edge
                            text(dc, caption.value, -1, c.byref(rect(radius,edge,right-3*button,edge+bar)), 0x8824)
                            for i, label in enumerate(("×", "❐" if full else "□", "–")):
                                x = right-(i+1)*button
                                text(dc, label, -1, c.byref(rect(x,edge,x+button,edge+bar)), 0x25)
                        finally:
                            select(dc, old)
                            delete(bg)
                            release(h, dc)
                    return 1 if msg == 0x86 else 0
                elif msg == 0x84:  # WM_NCHITTEST
                    x, y = c.c_short(lp).value-r.left, c.c_short(lp >> 16).value-r.top
                    if not full and flags & 0x40000:
                        side = -1 if x < edge else 1 if x >= width-edge else 0
                        if y < edge:
                            return 13 if side < 0 else 14 if side > 0 else 12
                        if y >= height-edge:
                            return 16 if side < 0 else 17 if side > 0 else 15
                        if side:
                            return 10 if side < 0 else 11
                    if y < edge + bar:
                        slot = (width-edge-1-x) // button
                        if slot == 0:
                            return 20
                        if slot == 1 and flags & 0x10000:
                            return 9
                        if slot == 2 and flags & 0x20000:
                            return 8
                        return 2
                    return 1
                elif msg == 0xa1 and wp in (8,9,20):
                    post(h, 0x112, {8:0xf020, 9:0xf120 if full else 0xf030, 20:0xf060}[wp], 0)
                    return 0
        except Exception:
            logging.exception("Falha na moldura da janela")
        return forward(h, msg, wp, lp)

    proc = callback(frame)
    if install(hwnd, proc, 311, 0):
        owner._desktop_frame_ref = proc
        owner._desktop_frame_hwnd = hwnd
        position(hwnd, None, 0, 0, 0, 0, 0x37)



def _rodar_com_topo(programa, sem_janela=False):
    import sys
    if sem_janela or sys.platform != "win32":
        return programa.rodar(sem_janela=sem_janela)
    try:
        import webview
    except ImportError:
        return programa.rodar(sem_janela=sem_janela)
    criar = webview.create_window
    def primeira(*args, **kwargs):
        # Só a janela inicial. Preservar pop-ups e o núcleo compartilhado.
        webview.create_window = criar
        return janela_desktop(criar(*args, **kwargs))
    webview.create_window = primeira
    try:
        return programa.rodar(sem_janela=sem_janela)
    finally:
        if webview.create_window is primeira:
            webview.create_window = criar


import os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
NUCLEO = os.path.abspath(os.path.join(AQUI, '..', '..', '_COMUM', '_NUCLEO_ROBOS'))
sys.path.insert(0, NUCLEO); sys.path.insert(0, AQUI)
from nucleo_app import Programa, preparar_saida_sem_console, ja_aberto, janela_edge  # noqa: E402
from sutil import VERSAO  # noqa: E402
from sutil.app_api import Sutil  # noqa: E402

PORTA = int(os.environ.get('SUTIL_PORTA', '47881'))


class ProgramaSutil(Programa):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        if os.environ.get('SUTIL_DADOS'):          # só para testes isolados
            self.dados = os.environ['SUTIL_DADOS']; self.saida = os.path.join(self.dados, 'SAIDA'); os.makedirs(self.saida, exist_ok=True)
        self.s = Sutil(self.dados, self.saida)

    def api(self, rota, d):
        if not rota.startswith('/api/sutil/'): return super().api(rota, d)
        S, ac = self.s, rota[len('/api/sutil/'):]
        tabela = {
            'inicio': lambda: S.inicio(),
            'colar': lambda: S.entrada(texto=str(d.get('texto', '')), origem_texto=str(d.get('origem', ''))[:120]),
            'abrir': lambda: S.entrada(caminho=str(d['caminho'])),
            'trocar_tipo': lambda: S.trocar_tipo(str(d['coluna']), str(d['tipo'])),
            'analisar': lambda: S.analisar(),
            'fonte_mega': lambda: S.fonte_mega(),
            'mega': lambda: S.analisar_mega(d.get('inicio'), d.get('fim'), d.get('pista') or None),
            'pista_entender': lambda: S.pista_entender(str(d.get('frase', ''))),
            'pista_testar': lambda: S.pista_testar(str(d.get('frase', ''))),
            'feedback': lambda: S.feedback(str(d['id']), str(d['tipo'])),
            'aprendizado': lambda: S.aprendizado(),
            'ao15': lambda: S.ao15(),
            'estado15': lambda: S.estado15(),
            'treino': lambda: S.treino(),
            'abrir_treino': lambda: S.abrir_treino(str(d['caminho'])),
            'regua': lambda: S.regua(bool(d.get('rapida', True))),
            'regua_ver': lambda: S.regua_ver(),
            'grafo': lambda: S.grafo(),
            'exportar': lambda: S.exportar(),
            'config': lambda: S.config(d.get('novo')),
            'codigo': lambda: S.codigo(str(d['pasta']), bool(d.get('so_raiz', True))),
            'restaurar': lambda: S.restaurar(),
        }
        if ac not in tabela: raise ValueError('ação desconhecida: ' + ac)
        try:
            return tabela[ac]()
        except KeyError as e:
            raise ValueError(f'faltou o campo {e}')


if __name__ == '__main__':
    preparar_saida_sem_console('sutil')
    if ja_aberto(PORTA, 'sutil') and '--sem-janela' not in sys.argv:
        janela_edge(f'http://127.0.0.1:{PORTA}/', 'sutil'); sys.exit(0)
    _rodar_com_topo(ProgramaSutil('sutil', 'SUTIL · Padrões sutis (MCR Leve)', AQUI, PORTA, versao=VERSAO), sem_janela='--sem-janela' in sys.argv)
