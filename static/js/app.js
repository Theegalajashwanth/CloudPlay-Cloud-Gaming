async function api(url, method="GET", body=null) {
  const options={method, headers:{"Content-Type":"application/json"}};
  if(body) options.body=JSON.stringify(body);
  const response=await fetch(url, options);
  const data=await response.json();
  if(!response.ok) throw new Error(data.message || "Request failed");
  return data;
}
function message(id,text,error=false){const el=document.getElementById(id);if(el){el.textContent=text;el.className="message "+(error?"error":"success");}}
async function joinGame(){try{const d=await api("/api/join","POST",{});message("gameMessage",d.message);refresh();}catch(e){message("gameMessage",e.message,true);}}
async function leaveGame(){try{const d=await api("/api/leave","POST",{});message("gameMessage",d.message);refresh();}catch(e){message("gameMessage",e.message,true);}}
async function simulateTraffic(){try{const d=await api("/api/simulate","POST",{count:5});message("adminMessage",d.message);refresh();}catch(e){message("adminMessage",e.message,true);}}
async function resetDemo(){try{const d=await api("/api/reset","POST",{});message("adminMessage",d.message);refresh();}catch(e){message("adminMessage",e.message,true);}}
async function crashServer(id){if(!confirm("Stop "+id+" for failure testing?"))return;try{const d=await api("/api/crash","POST",{server_id:id});message("adminMessage",d.message);refresh();}catch(e){message("adminMessage",e.message,true);}}
async function refresh(){
 const rows=document.getElementById("serverRows"); if(!rows)return;
 try{
  const d=await api("/api/status");
  document.getElementById("players").textContent=d.active_players;
  document.getElementById("online").textContent=d.online_servers;
  document.getElementById("total").textContent=d.total_servers;
  document.getElementById("capacity").textContent=d.capacity;
  rows.innerHTML=d.servers.map(s=>`<tr><td><b>${s.id}</b></td><td><span class="status ${s.status==="Online"?"ok":"bad"}">${s.status}</span></td><td>${s.players}/10</td><td>${s.cpu}%</td><td>${s.ram}%</td><td>${s.latency} ms</td><td><button class="textbtn" onclick="crashServer('${s.id}')">Stop server</button></td></tr>`).join("") || '<tr><td colspan="7">No servers available</td></tr>';
  document.getElementById("events").innerHTML=d.events.map(e=>`<div class="event"><time>${e.time}</time><span>${e.message}</span></div>`).join("") || "No activity yet";
 }catch(e){rows.innerHTML='<tr><td colspan="7">Unable to load server status</td></tr>';}
}
document.addEventListener("DOMContentLoaded",()=>{refresh();setInterval(refresh,2500);});
