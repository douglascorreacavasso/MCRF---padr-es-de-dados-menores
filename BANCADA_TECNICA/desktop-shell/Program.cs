using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;
using System.Diagnostics;
using System.Net;
using System.Net.Sockets;
using System.Text.Json;
static class Program {
 [STAThread] static void Main(string[] args){ApplicationConfiguration.Initialize();using var m=new Mutex(true,"MRCF.Desktop.Shell.v12",out bool created);if(!created)return;Application.Run(new Window(args));}
}
sealed class Window:ChromeWindow {
 readonly WebView2 view=new(){Dock=DockStyle.Fill};
 readonly string[] args;
 Process? backend;
 string? origin;
 bool closing;
 int active;
 public Window(string[] a){
  args=a;Text="MRCF Técnico — Bancada de blocos";Size=new Size(1260,900);MinimumSize=new Size(700,520);
  BackColor=Color.FromArgb(16,22,35);view.DefaultBackgroundColor=BackColor;Controls.Add(view);
  Shown+=async(_,_)=>{try{await Start();}catch(Exception e){MessageBox.Show(e.Message,"MRCF",MessageBoxButtons.OK,MessageBoxIcon.Error);Close();}};
  FormClosing+=(_,e)=>{if(active>0){e.Cancel=true;MessageBox.Show("Aguarde a operação local terminar para fechar.","MRCF");}else closing=true;};
  FormClosed+=(_,_)=>{if(backend!=null){try{if(!backend.HasExited){backend.Kill();backend.WaitForExit(3000);}}finally{backend.Dispose();}}};
 }
 async Task<string> BrowserJson(CoreWebView2 core,string path){await core.ExecuteScriptAsync("window.__qa=null;fetch("+JsonSerializer.Serialize(path)+").then(r=>r.json()).then(x=>window.__qa=x)"); for(int i=0;i<100;i++){await Task.Delay(50);string x=await core.ExecuteScriptAsync("window.__qa");if(x!="null")return x;}throw new IOException("Rota browser sem resposta");}
 async Task Start(){
  var qa=Environment.GetEnvironmentVariable("MRCF_WINDOW_QA");
  if(!string.IsNullOrEmpty(qa)){await ShellQa(view,Path.Combine(Path.GetDirectoryName(qa)!,"profile-mrcf"),qa);return;}
  string program=Path.Combine(AppContext.BaseDirectory,"MRCF-Tecnico.exe");
  if(!File.Exists(program))throw new IOException("Motor original não localizado.");
  foreach(var existing in Process.GetProcessesByName("MRCF-Tecnico")){using(existing){try{if(string.Equals(existing.MainModule?.FileName,program,StringComparison.OrdinalIgnoreCase))throw new IOException("A bancada original já está em execução. Encerre-a antes de abrir outra janela.");}catch(System.ComponentModel.Win32Exception){throw new IOException("Não foi possível confirmar se a bancada original está livre.");}}}
  string? profile=null;
  if(args.Length==2&&args[0]=="--perfil")profile=Path.GetFullPath(args[1]);else if(args.Length!=0)throw new ArgumentException("Argumentos da janela inválidos.");
  var tcp=new TcpListener(IPAddress.Loopback,0);tcp.Start();int port=((IPEndPoint)tcp.LocalEndpoint).Port;tcp.Stop();
  origin="http://127.0.0.1:"+port;
  var start=new ProcessStartInfo(program){UseShellExecute=false,CreateNoWindow=true,WorkingDirectory=AppContext.BaseDirectory};
  start.ArgumentList.Add("--sem-janela");start.ArgumentList.Add("--porta");start.ArgumentList.Add(port.ToString());
  if(profile!=null){start.ArgumentList.Add("--perfil");start.ArgumentList.Add(profile);}
  backend=Process.Start(start)??throw new IOException("Motor não iniciou.");
  using var client=new HttpClient(){Timeout=TimeSpan.FromSeconds(2)};
  bool ready=false;
  for(int i=0;i<100;i++){if(closing)return;if(backend.HasExited)throw new IOException("Motor encerrou.");try{using var doc=JsonDocument.Parse(await client.GetStringAsync(origin+"/api/estado"));if(doc.RootElement.GetProperty("version").GetString()=="1.2.0"){ready=true;break;}}catch(Exception ex) when(ex is HttpRequestException or TaskCanceledException or JsonException or KeyNotFoundException){}await Task.Delay(200);}
  if(!ready)throw new IOException("Motor não respondeu.");
  var userData=profile==null?Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"MRCF Tecnico Blocos Candidato","WebView2"):Path.Combine(profile,"webview2");
  var env=await CoreWebView2Environment.CreateAsync(null,userData);await view.EnsureCoreWebView2Async(env);
  var core=view.CoreWebView2;
  core.Settings.AreDevToolsEnabled=false;core.Settings.IsStatusBarEnabled=false;
  core.NavigationStarting+=(_,e)=>{if(!e.Uri.StartsWith(origin+"/",StringComparison.Ordinal))e.Cancel=true;};
  core.NewWindowRequested+=(_,e)=>e.Handled=true;
  core.AddWebResourceRequestedFilter("*",CoreWebView2WebResourceContext.All);
  core.WebResourceRequested+=(_,e)=>{
   if(Uri.TryCreate(e.Request.Uri,UriKind.Absolute,out var u)&&(u.Scheme=="http"||u.Scheme=="https")&&!e.Request.Uri.StartsWith(origin+"/",StringComparison.Ordinal))e.Response=env.CreateWebResourceResponse(null,403,"Blocked","Content-Type: text/plain");
   if(e.Request.Method=="POST"&&e.Request.Uri.StartsWith(origin+"/api/",StringComparison.Ordinal))active++;
  };
  core.WebResourceResponseReceived+=(_,e)=>{if(e.Request.Method=="POST"&&e.Request.Uri.StartsWith(origin+"/api/",StringComparison.Ordinal)&&active>0)active--;};
  await BindChrome(core,s=>s.StartsWith(origin+"/",StringComparison.Ordinal));
  var proof=Environment.GetEnvironmentVariable("MRCF_ROUTE_QA");
  if(!string.IsNullOrEmpty(proof)){
   core.NavigationCompleted+=async (_,e)=>{
    try{
      using var qaClient=new HttpClient(){Timeout=TimeSpan.FromSeconds(3)}; if(!e.IsSuccess)throw new IOException("Navegação falhou");
      await Task.Delay(200);
      var initial=await core.ExecuteScriptAsync("Boolean(document.querySelector('#demo')&&document.querySelector('#analisar')&&document.querySelectorAll('.mrc-shell-controls button').length===3)");
      var direct=await qaClient.GetStringAsync(origin+"/api/demo");var via=await BrowserJson(core,"/api/demo");
      bool parity=JsonSerializer.Serialize(JsonDocument.Parse(direct).RootElement)==JsonSerializer.Serialize(JsonDocument.Parse(via).RootElement);
      var uri=core.Source;using(var shot=File.Create(proof+(uri.EndsWith("/blocos")?".blocks.png":".simple.png")))await core.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,shot);
      if(uri.EndsWith("/")){if(initial!="true"||!parity)throw new IOException("Controles/rota inicial");core.Navigate(origin+"/blocos");}
      else if(uri.EndsWith("/blocos")){var controls=await core.ExecuteScriptAsync("document.querySelectorAll('.mrc-shell-controls button').length===3");var blocks=await qaClient.GetStringAsync(origin+"/api/blocos/demo");var blockVia=await BrowserJson(core,"/api/blocos/demo");bool p2=JsonSerializer.Serialize(JsonDocument.Parse(blocks).RootElement)==JsonSerializer.Serialize(JsonDocument.Parse(blockVia).RootElement);File.WriteAllText(proof,JsonSerializer.Serialize(new{simpleParity=parity,blocksParity=p2,controls=controls=="true",profileIsolated=profile!=null,backendVersion="1.2.0",scope="read-only synthetic demo routes; no analysis, no report writes"}));Close();}
    }catch(Exception error){File.WriteAllText(proof,error.ToString());Close();}
   };
  }
  core.Navigate(origin+"/");
 }
}
