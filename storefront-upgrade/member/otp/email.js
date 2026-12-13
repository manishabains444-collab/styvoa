// The password-only project has no access to store data. Keep its tokens out of Firebase Auth persistence.
function setupEmailLogin(config) {
  const form=$('mail-login'),mail=$('sty-email'),pass=$('sty-password'),code=$('sty-code');
  const go=$('sty-continue'),mode=$('sty-mode'),back=$('sty-back'),send=$('sty-resend'),reset=$('sty-reset');
  const message=t=>$('sty-mail-message').textContent=t;
  let step,register=false,busy=false,session='',proof='',until=0,interval;
  function tick() {
    const seconds=Math.ceil((until-Date.now())/1000);
    send.disabled=busy||seconds>0;
    send.textContent=seconds>0?'Resend in '+seconds+'s':'Send a new code';
    if (seconds<=0) clearInterval(interval);
  }
  function screen(next) {
    step=next;
    const password=step==='password',verify=step==='code';
    pass.value=code.value='';
    mail.readOnly=step!=='email';
    pass.disabled=$('sty-pass-step').hidden=!password;
    code.disabled=$('sty-code-step').hidden=!verify;
    pass.required=password;
    pass.autocomplete=register?'new-password':'current-password';
    pass.minLength=register?10:1;
    $('sty-pass-hint').textContent=register?'Create a unique Styvoa password of at least 10 characters. Never use your Gmail password.':'Use your Styvoa password. Never enter your Gmail password here.';
    code.required=verify;code.readOnly=busy;
    go.textContent=verify?'Verify and sign in':password?(register?'Create account and send code':'Send email code'):'Continue';
    mode.hidden=verify;
    mode.textContent=register?'I already have a Styvoa password':'Create a Styvoa account';
    back.hidden=step==='email';
    reset.hidden=register;
    message('');
    if (!verify) {session=proof='';clearInterval(interval)}
    if (password) pass.focus();
    if (verify) code.focus();
  }
  async function request(url,body,google=false) {
    const r=await fetch(url,{method:'POST',credentials:'omit',cache:'no-store',referrerPolicy:'no-referrer',
      headers:{'Content-Type':google?'application/json':'text/plain;charset=UTF-8'},
      body:JSON.stringify(body),signal:AbortSignal.timeout(25000)});
    const result=await r.json();
    if (!r.ok || result.error) throw Error(google?'password':result.error||'service');
    return result;
  }
  const identity=(op,data)=>request('https://identitytoolkit.googleapis.com/v1/accounts:'+op+'?key='+config.key,data,true);
  async function issue() {
    const result=await request(config.url,{op:'send',token:proof});
    if (!/^[a-f0-9]{128}$/.test(result.session||'')) throw Error('service');
    session=result.session;
    screen('code');
    until=Date.now()+60000;
    clearInterval(interval);
    interval=setInterval(tick,1000);
    message('Code sent to '+mail.value);
  }
  async function run(task) {
    if (busy || closeSwitch || $('google').disabled) return;
    busy=true;code.readOnly=true;
    const buttons=[go,mode,back,reset,send,$('google')];
    buttons.forEach(b=>b.disabled=true);
    message('Please wait…');
    try {await task()} catch(err) {
      const errors={password:'Check your email and Styvoa password. You can also reset your password or continue with Google.',
        invalid:'Incorrect or expired code. Request a new code if needed.',slow:'Please wait before requesting another code. Daily limits apply.',
        google:'This email is already linked to another sign-in method. Continue with Google.',
        quota:'Email delivery has reached its daily limit. Continue with Google or try later.'};
      message(errors[err.message]||'Email sign-in is unavailable. Try again later or continue with Google.');
    } finally {
      busy=false;code.readOnly=false;
      buttons.forEach(b=>b.disabled=false);
      if(step==='code')tick();
    }
  }
  function clear() {register=false;mail.value='';screen('email')}
  back.onclick=()=>{clear();mail.focus()};
  mode.onclick=()=>{
    register=!register;
    screen(mail.checkValidity()?'password':'email');
    if (step==='email') {message(register?'Enter your email to create an account.':'Enter your email to sign in.');mail.focus()}
  };
  reset.onclick=()=>run(async()=>{
    await identity('sendOobCode',{requestType:'PASSWORD_RESET',email:mail.value.trim()});
    message('If an account exists, check your email for a password reset link.');
  });
  send.onclick=()=>run(issue);
  form.onsubmit=ev=>{
    ev.preventDefault();
    if (step==='email') {screen('password');return}
    run(async()=>{
      if (step==='password') {
        if (register && pass.value.length<10) throw Error('password');
        const login=identity(register?'signUp':'signInWithPassword',
          {email:mail.value.trim(),password:pass.value,returnSecureToken:true});
        pass.value='';
        const result=await login;
        if(!result.idToken)throw Error('password');
        proof=result.idToken;
        register=false;
        screen('code');
        await issue();
        return;
      }
      if (!session) {message('Request a new code first.');return}
      const previous=auth.currentUser;
      if(previous?.isAnonymous && !await confirmSwitch(await previousReferences(previous.uid))) {message('');return}
      if(auth.currentUser!==previous) throw Error('changed');
      const result=await request(config.url,{op:'verify',session,code:code.value});
      if(!result.token || auth.currentUser!==previous) throw Error('changed');
      clear();
      await signInWithCustomToken(auth,result.token);
    });
  };
  $('google').addEventListener('click',clear);
  window.addEventListener('pagehide',clear);
  clear();
}
