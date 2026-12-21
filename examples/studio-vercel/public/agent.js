const $ = s=>document.querySelector(s), fr=document.documentElement.lang==='fr', t=(a,b)=>fr?a:b;
$('form').addEventListener('submit', async event=>{
  event.preventDefault();
  if ($('button').disabled) return;
  $('button').disabled=true;
  $('#status').textContent=t('Recherche en cours…','Working…');
  $('article').textContent='';
  $('ul').replaceChildren();
  try {
    const r=await fetch('/api/chat',{method:'POST',credentials:'omit',redirect:'error',
      headers:{Authorization:'Bearer '+$('#access').value,'Content-Type':'application/json'},
      body:JSON.stringify({question:$('#question').value})});
    if (!r.ok) {
      $('#status').textContent=r.status===401?t('Code d’accès incorrect.','Check your access code.'):
        r.status===429?t('Trop de demandes. Réessayez plus tard.','Too many requests. Please try later.'):
        t('Réponse indisponible. Votre question est conservée.','No response. Your question is still here.');
      return;
    }
    const v=await r.json();
    $('#status').textContent=v.complete?t('Réponse','Answer'):t('Réponse incomplète','Incomplete answer');
    $('article').textContent=v.text;
    for (const url of v.sources) {
      const link=document.createElement('a'), item=document.createElement('li');
      link.href=url; link.target='_blank'; link.rel='noopener noreferrer'; link.textContent=new URL(url).hostname;
      item.append(link); $('ul').append(item);
    }
  } catch { $('#status').textContent=t('Connexion interrompue.','Connection interrupted.'); }
  finally { $('button').disabled=false; }
});
