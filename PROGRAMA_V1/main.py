# -*- coding: utf-8 -*-
"""SUTIL · Padrões sutis (MCR Leve) — item 16. Programa do Windows (janela própria) na base comum _NUCLEO_ROBOS.
Escrito por Claude em 20/11/2026 (infraestrutura), seguindo o desenho V2 (TELAS_V2\\NAVEGACAO.md e o documento de desenvolvimento).
Uso:  SUTIL.bat   |   python main.py --sem-janela   (só o servidor, para testes: http://127.0.0.1:47881/)"""
def janela_desktop(win):
    """Windows. Reutiliza o cabeçalho do aplicativo, sem título duplicado."""
    import sys
    if sys.platform != 'win32' or not hasattr(win.events, 'before_show'):
        return win

    def comando_janela_v2(action):
        import ctypes as c
        from ctypes import wintypes as w
        u = c.WinDLL('user32')
        h = w.HWND(win.native.Handle.ToInt64())
        if action in ('min', 'max', 'close'):
            cmd = {'min':0xf020,'max':0xf120 if u.IsZoomed(h) else 0xf030,'close':0xf060}
            u.PostMessageW(h, 0x112, cmd[action], 0)
        elif action == 'move':
            u.PostMessageW(h, 0xA1, 2, 0)
        elif win.resizable and not u.IsZoomed(h):
            hit = {'w':10,'e':11,'n':12,'nw':13,'ne':14,'s':15,'sw':16,'se':17}
            if action in hit:
                u.PostMessageW(h, 0xA1, hit[action], 0)

    attached = False
    def attach():
        nonlocal attached
        if attached:
            return
        from System.Drawing import Region
        from System.Drawing.Drawing2D import GraphicsPath
        from System.Windows.Forms import FormWindowState, FormBorderStyle, Screen
        form = win.native
        def resize(*args):
            if form.IsDisposed or form.WindowState == FormWindowState.Minimized:
                return
            w, h = int(form.Width), int(form.Height)
            if min(w, h) < 64:
                return
            if form.WindowState == FormWindowState.Maximized:
                form.Region = None
                return
            r = min(30, round(14 * int(getattr(form, 'DeviceDpi', 96)) / 96))
            shape = GraphicsPath()
            try:
                shape.AddArc(0, 0, 2*r, 2*r, 180, 90)
                shape.AddArc(w-2*r, 0, 2*r, 2*r, 270, 90)
                shape.AddLine(w, r, w, h)
                shape.AddLine(w, h, 0, h)
                shape.CloseFigure()
                form.Region = Region(shape)
            finally:
                shape.Dispose()
        def monitor(*args):
            if form.WindowState == FormWindowState.Normal:
                form.MaximizedBounds = Screen.FromControl(form).WorkingArea
        form.FormBorderStyle = getattr(FormBorderStyle, 'None')
        attached = True
        form.Resize += resize
        form.LocationChanged += monitor
        monitor()
        resize()

    def loaded():
        if not win.evaluate_js(r"""
(() => {
 if (document.getElementById('desktop-controls-v2')) return true;
 const api = window.pywebview?.api;
 if (!api?.comando_janela_v2) return false;
 const send = action => api.comando_janela_v2(action);
 const box = document.createElement('div');
 box.id = 'desktop-controls-v2';
 box.setAttribute('role','group');
 box.setAttribute('aria-label','Janela');
 box.style.cssText='display:flex;align-items:center;gap:4px;position:fixed;right:10px;top:8px;z-index:2147483646;color:#fff;user-select:none';
 const grip=document.createElement('span');
 grip.textContent='⠿';
 grip.title='Arrastar janela';
 grip.style.cssText='cursor:move;font:20px/28px Segoe UI Symbol,sans-serif;padding:0 4px;color:inherit';
 box.append(grip);
 for (const [act,icon,label] of [['min','−','Minimizar'],['max','□','Maximizar ou restaurar'],['close','×','Fechar']]) {
   const b=document.createElement('button');
   b.type='button'; b.title=label; b.setAttribute('aria-label',label);
   b.textContent=icon;
   b.style.cssText='all:initial;box-sizing:border-box;display:grid;place-items:center;width:30px;height:30px;cursor:pointer;font:16px/1 Segoe UI,sans-serif;color:inherit;border:1px solid #8886;border-radius:8px;background:#8882';
   b.onmouseenter=()=>b.style.background=act==='close'?'#c03232':'#8885';
   b.onmouseleave=()=>b.style.background='#8882';
   b.onfocus=()=>b.style.outline='2px solid currentColor';
   b.onblur=()=>b.style.outline='';
   b.onclick=e=>{e.stopPropagation();send(act)};
   box.append(b);
 }
 document.body.append(box);
 let head;
 function sync(){
   const next=document.querySelector('.titulo') || document.querySelector('header,.topbar,.topo,.top,.titulo');
   if(next && next!==head){
     head=next;
     head.style.setProperty('padding-right','148px','important');
     head.style.setProperty('box-sizing','border-box','important');
     if(getComputedStyle(head).display==='flex') head.style.flexWrap='wrap';
   }
   const bounds=head?.getBoundingClientRect();
   box.style.top=(bounds && bounds.top>=-1 && bounds.top<32 ? Math.max(5,bounds.top+(Math.min(62,bounds.height)-30)/2):7)+'px';
   box.style.color=head?getComputedStyle(head).color:'white';
   box.style.background=(!bounds || bounds.bottom<34 || bounds.top>32)?'#202329':'transparent';
   if(box.style.background==='#202329'||box.style.background==='rgb(32, 35, 41)') box.style.color='white';
   box.style.borderRadius='8px';
   box.hidden=!!document.fullscreenElement;
   box.style.display=box.hidden?'none':'flex';
 }
 sync();
 window.addEventListener('resize',sync);
 document.addEventListener('fullscreenchange',sync);
 window.addEventListener('scroll',sync,{passive:true});
 new MutationObserver(()=>{if(!head?.isConnected)sync();if(!box.isConnected)document.body.append(box)}).observe(document.body,{childList:true,subtree:true});
 document.addEventListener('mousedown',e=>{
   if(e.button!==0 || e.target.closest('button,input,textarea,a,select,[role=button],[onclick],[contenteditable],label,canvas,svg,.chip,[data-action]'))return;
   if(e.target===grip || e.target===head || (head?.contains(e.target)&&e.target.matches('h1,h2,.brand,.marca,strong,small'))){
     e.preventDefault();send(e.detail===2?'max':'move');
   }
 });
 for(const [edge,style] of Object.entries({n:'top:0;left:6px;right:6px;height:4px',s:'bottom:0;left:6px;right:6px;height:4px',w:'left:0;top:6px;bottom:6px;width:4px',e:'right:0;top:6px;bottom:6px;width:4px',sw:'left:0;bottom:0',se:'right:0;bottom:0',nw:'left:0;top:0',ne:'right:0;top:0'})){
   const el=document.createElement('div');
   el.style.cssText='position:fixed;z-index:2147483647;cursor:'+edge+'-resize;'+style+(edge.length===2?';width:9px;height:9px':'');
   el.onmousedown=e=>{if(!e.button){e.preventDefault();send(edge)}};
   document.body.append(el);
 }
 return true;
})()

"""):
            return
        from System import Action
        win.native.Invoke(Action(attach))

    win.expose(comando_janela_v2)
    win.events.loaded += loaded
    return win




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
