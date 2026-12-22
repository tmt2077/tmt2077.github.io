"use strict";
// 独立的白模查看器。模型文件只含位置、四边面、遮蔽和玻璃标记。
(() => {
  const radians = Math.PI / 180;
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const unit = a => a.map(x => x / Math.hypot(...a));
  const cross = (a, b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
  const vec = (a, s, b) => a.map((x, i) => x + s*b[i]);
  const key = unit([-.46, -.56, .92]);
  const right = unit(cross([0,0,1], key));
  const up = cross(key, right);

  // 位置量化最大误差小于 0.4 mm。四角坐标仅用于勾边，显示时不绘制剖分对角线。
  async function unpack(text, expected) {
    const bytes = Uint8Array.from(atob(text), c => c.charCodeAt(0));
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
    const raw = await new Response(stream).arrayBuffer();
    const view = new DataView(raw);
    const n = view.getUint32(4, true), count = view.getUint32(8, true), side = view.getUint32(12, true);
    if (view.getUint32(0, true) !== 0x3151484d || !n || n > 200000 || count !== expected ||
        side !== 256 || raw.byteLength !== 44 + 6*n + 21*count + side*side) throw Error("网格数据有误");
    const [x0,y0,z0,w,l,h,span] = new Float32Array(raw, 16, 7);
    const data = new Uint16Array(raw, 44, n*3);
    const indices = 44 + n*6;
    const ao = new Uint8Array(raw, indices + 16*count, count*4);
    const glass = new Uint8Array(raw, indices + 20*count, count);
    const floor = new Uint8Array(raw, indices + 21*count, side*side);
    const vertices = new Float32Array((count+1)*4*7);
    const faces = new Uint32Array((count+1)*6);
    const positions = new Float32Array(n*3);
    for (let j = 0; j < n; ++j) {
      positions[j*3] = x0 + w*data[j]/65535;
      positions[j*3+1] = y0 + l*data[n+j]/65535;
      positions[j*3+2] = z0 + h*data[2*n+j]/65535;
    }
    for (let i = 0; i <= count; ++i) {
      const base = i*4;
      for (let k = 0; k < 4; ++k) {
        const a = (base+k)*7, u = +(k===1 || k===2), v = +(k>=2);
        if (i === count) {
          vertices[a] = (u-.5)*span;
          vertices[a+1] = (v-.5)*span;
          vertices[a+2] = -.015;
          vertices[a+6] = 2;
        } else {
          const index = view.getUint32(indices + 4*(k*count+i), true);
          if (index>=n) throw Error("顶点索引越界");
          vertices[a] = positions[index*3];
          vertices[a+1] = positions[index*3+1];
          vertices[a+2] = positions[index*3+2];
          vertices[a+5] = ao[base+k]/255;
          vertices[a+6] = glass[i];
        }
        vertices[a+3] = u;
        vertices[a+4] = v;
      }
      faces[6*i] = base; faces[6*i+1] = base+1; faces[6*i+2] = base+2;
      faces[6*i+3] = base; faces[6*i+4] = base+2; faces[6*i+5] = base+3;
    }
    return { vertices, positions, faces, count, floor, side, span, center: [0,0,z0+h*.49] };
  }

  function attachKit(model, packed) {
    const [parts,runs]=JSON.parse(packed);
    const moves=new Int16Array((model.count+1)*16);
    const groups=[0,0,0,0], faces=[0,0,0,0], seen=new Set();
    let first=0;
    for (const [last,id] of runs) {
      const part=parts[id];
      if (!part || last<=first || last>model.count || part[3]<1 || part[3]>4) throw Error("拼装分区有误");
      if (!seen.has(id)) { groups[part[3]-1]++; seen.add(id); }
      faces[part[3]-1]+=last-first;
      for(let i=first*16;i<last*16;i+=4) moves.set(part,i);
      first=last;
    }
    if(first!==model.count || seen.size!==parts.length) throw Error("拼装数据不完整");
    model.kit={moves,groups,faces};
  }

  const vertex = `#version 300 es
    precision highp float;
    layout(location=0) in vec3 pos;
    layout(location=1) in vec2 uv;
    layout(location=2) in vec2 finish;
    layout(location=3) in vec4 part;
    uniform float phase, spread;
    flat out float stage;
    uniform vec3 center, axisX, axisY, axisZ;
    uniform vec4 lens;
    uniform bool shadowPass;
    uniform mat3 light;
    uniform vec3 pivot;
    out vec3 world;
    out vec3 lightUV;
    out vec2 grid;
    out vec2 coat;
    void main() {
      stage=phase>0.?part.w:0.;
      if(stage>phase){gl_Position=vec4(2.,2.,2.,1.);return;}
      world=pos+part.xyz*(spread*.001); grid=uv; coat=finish;
      vec3 ls = light*(world-pivot);
      lightUV=ls*.5+.5;
      if (shadowPass) {
        gl_Position = vec4(ls, 1.);
      } else {
        vec3 r=world-center;
        float d=lens.x-dot(r,axisZ);
        gl_Position=vec4(dot(r,axisX)*lens.y,dot(r,axisY)*lens.z,1.0002*d-lens.w,d);
      }
    }`;

  const fragment = `#version 300 es
    precision highp float;
    precision highp sampler2DShadow;
    in vec3 world;
    in vec3 lightUV;
    in vec2 grid;
    in vec2 coat;
    uniform vec3 sun;
    uniform sampler2DShadow depthMap;
    uniform sampler2D contactMap;
    uniform float lineWeight;
    uniform float shadowTexel;
    uniform float wire, spread;
    flat in float stage;
    out vec4 colour;
    float shade(float facing, float floorMask) {
      if(any(greaterThan(abs(lightUV-.5),vec3(.5))))return 1.;
      float bias = (1.02+1.85*(1.-facing))*shadowTexel;
      float width = shadowTexel * mix(1.23,3.4,floorMask);
      float sum=0.;
      for(int i=0;i<12;i++){
        float t=float(i)*2.399963;
        vec2 offset=vec2(cos(t),sin(t))*sqrt((float(i)+.5)/12.);
        sum+=texture(depthMap,vec3(lightUV.xy+offset*width,lightUV.z-bias));
      }
      return sum/12.;
    }
    void main() {
      vec3 n=normalize(cross(dFdx(world),dFdy(world)));
      vec2 dx=dFdx(grid), dy=dFdy(grid);
      float facing=max(0.,dot(n,sun));
      float ground=step(1.5,coat.y);
      float shadow=shade(facing,ground);
      if(ground>.5) {
        float ao=texture(contactMap,grid).r;
        float radial=1.-smoothstep(.28,.5,length(grid-.5));
        float a=radial*min(.8,(1.-ao)*.71*(1.-spread)+(1.-shadow)*.21);
        colour=vec4(.238,.25,.29,a);
        return;
      }
      float skylight=.5+.5*n.z;
      float occlusion=mix(.53,1.,sqrt(clamp(coat.x,0.,1.)));
      float sunbeam=facing*shadow;
      float bounce=max(0.,dot(n,vec3(.78,.49,.39)));
      vec3 clay=(vec3(.475,.517,.58)+skylight*vec3(.205,.183,.165)+.076*bounce)*occlusion;
      clay+=vec3(.302,.274,.225)*sunbeam;
      clay*=1.-.19*coat.y;
      if(stage>.5){
        vec3 accent=stage<1.5?vec3(.736,.822,.915):stage<2.5?vec3(.29,.79,.794):
                    stage<3.5?vec3(1.05,.674,.341):vec3(.838,.46,.635);
        clay=clay*accent;
      }
      vec2 bit=min(grid,1.-grid)/max(vec2(.000001),sqrt(dx*dx+dy*dy));
      float edge=1.-smoothstep(0.,lineWeight,min(bit.x,bit.y));
      vec3 soft=mix(clay,vec3(1.),.13);
      float thin=clamp(.5/max(length(dx),length(dy)),.23,1.);
      vec3 cage=mix(soft,vec3(.062,.092,.145),edge*.92*thin);
      colour=vec4(mix(clay,cage,wire),1.);
    }`;

  function renderer(canvas, gl, model) {
    const allocated = [];
    function resource(type) {
      const object = gl["create"+type]();
      allocated.push(() => gl["delete"+type](object));
      return object;
    }
    function compile(type, src) {
      const shader = gl.createShader(type);
      gl.shaderSource(shader, src);
      gl.compileShader(shader);
      if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(shader));
      return shader;
    }
    const vs = compile(gl.VERTEX_SHADER, vertex);
    function program(src) {
      const handle = resource("Program"), fs = compile(gl.FRAGMENT_SHADER, src);
      gl.attachShader(handle, vs); gl.attachShader(handle, fs);
      gl.linkProgram(handle); gl.deleteShader(fs);
      if (!gl.getProgramParameter(handle, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(handle));
      const uniforms = {};
      for(let i=0; i<gl.getProgramParameter(handle, gl.ACTIVE_UNIFORMS); ++i) {
        const name = gl.getActiveUniform(handle,i).name;
        uniforms[name] = gl.getUniformLocation(handle,name);
      }
      return {handle, uniforms};
    }
    const lightPass = program("#version 300 es\nprecision highp float; void main(){}");
    const main = program(fragment);
    gl.deleteShader(vs);
    const vao = resource("VertexArray");
    gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER,resource("Buffer"));
    gl.bufferData(gl.ARRAY_BUFFER,model.vertices,gl.STATIC_DRAW);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,resource("Buffer"));
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,model.faces,gl.STATIC_DRAW);
    for(const [slot,len,offset] of [[0,3,0],[1,2,12],[2,2,20]]) {
      gl.enableVertexAttribArray(slot);
      gl.vertexAttribPointer(slot,len,gl.FLOAT,false,28,offset);
    }
    if (model.kit) {
      gl.bindBuffer(gl.ARRAY_BUFFER,resource("Buffer"));
      gl.bufferData(gl.ARRAY_BUFFER,model.kit.moves,gl.STATIC_DRAW);
      gl.enableVertexAttribArray(3);
      gl.vertexAttribPointer(3,4,gl.SHORT,false,8,0);
    }
    const texture = gl.TEXTURE_2D;
    function createTexture(channel, min) {
      const t = resource("Texture");
      gl.activeTexture(gl.TEXTURE0+channel); gl.bindTexture(texture,t);
      gl.texParameteri(texture,gl.TEXTURE_MIN_FILTER,min);
      gl.texParameteri(texture,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
      gl.texParameteri(texture,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
      gl.texParameteri(texture,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
      return t;
    }
    const size = Math.min(2048, gl.getParameter(gl.MAX_TEXTURE_SIZE));
    const depth = createTexture(0,gl.LINEAR);
    gl.texImage2D(texture,0,gl.DEPTH_COMPONENT24,size,size,0,gl.DEPTH_COMPONENT,gl.UNSIGNED_INT,null);
    gl.texParameteri(texture,gl.TEXTURE_COMPARE_MODE,gl.COMPARE_REF_TO_TEXTURE);
    gl.texParameteri(texture,gl.TEXTURE_COMPARE_FUNC,gl.LEQUAL);
    const fbo = resource("Framebuffer");
    gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);
    gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,texture,depth,0);
    gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE);
    if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE) throw Error("无法建立阴影缓冲");
    const matrix = [0,1,2].flatMap(i=>[right[i],up[i],-key[i]].map(x=>x*2/model.span));
    function use(shader, isDepth) {
      const u=shader.uniforms;
      gl.useProgram(shader.handle);
      gl.uniform1i(u.shadowPass,isDepth?1:0);
      gl.uniformMatrix3fv(u.light,false,matrix);
      gl.uniform3fv(u.pivot,model.center);
    }
    // 同一拼装状态只生成一次阴影，旋转模型时沿用。
    gl.enable(gl.DEPTH_TEST);
    gl.disable(gl.BLEND);
    gl.depthMask(true);
    let lastPhase=-1, lastSpread=-1;
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    const contact=createTexture(1,gl.LINEAR_MIPMAP_LINEAR);
    gl.texImage2D(texture,0,gl.R8,model.side,model.side,0,gl.RED,gl.UNSIGNED_BYTE,model.floor);
    gl.generateMipmap(texture);
    use(main,false);
    const u=main.uniforms;
    gl.uniform1i(u.depthMap,0);
    gl.uniform1i(u.contactMap,1);
    gl.uniform1f(u.shadowTexel,1/size);
    gl.uniform3fv(u.sun,key);
    function draw(camera, wire, ratio, phase=0, spread=0) {
      gl.bindVertexArray(vao);
      if (phase!==lastPhase || spread!==lastSpread) {
        gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);
        gl.viewport(0,0,size,size); gl.clear(gl.DEPTH_BUFFER_BIT);
        use(lightPass,true);
        gl.uniform1f(lightPass.uniforms.phase,phase);
        gl.uniform1f(lightPass.uniforms.spread,spread);
        gl.drawElements(gl.TRIANGLES,model.count*6,gl.UNSIGNED_INT,0);
        gl.bindFramebuffer(gl.FRAMEBUFFER,null);
        lastPhase=phase; lastSpread=spread;
      }
      gl.viewport(0,0,canvas.width,canvas.height);
      gl.useProgram(main.handle);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(texture,depth);
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(texture,contact);
      gl.clearColor(0,0,0,0); gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      gl.uniform3fv(u.axisX,camera.x); gl.uniform3fv(u.axisY,camera.y);
      gl.uniform3fv(u.axisZ,camera.z); gl.uniform3fv(u.center,camera.target);
      gl.uniform4f(u.lens,camera.distance,camera.focal/camera.aspect,camera.focal,.056);
      gl.uniform1f(u.phase,phase);gl.uniform1f(u.spread,spread);
      gl.uniform1f(u.lineWeight,ratio*.96);
      gl.uniform1f(u.wire,wire?1:0);
      gl.disable(gl.BLEND);
      gl.drawElements(gl.TRIANGLES,model.count*6,gl.UNSIGNED_INT,0);
      if (camera.z[2]>.01) {
        gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
        gl.drawElements(gl.TRIANGLES,6,gl.UNSIGNED_INT,model.count*24);
      }
    }
    return { draw, release:()=>allocated.reverse().forEach(fn=>fn()) };
  }
  function cameraView(state, aspect) {
    const a=state.yaw, p=state.pitch;
    const z=[Math.sin(a)*Math.cos(p),-Math.cos(a)*Math.cos(p),Math.sin(p)];
    const x=[Math.cos(a),Math.sin(a),0], y=cross(z,x);
    const focal=1/Math.tan(16*radians);
    const origin=state.model.center;
    // 根据所有顶点的投影范围适配相机距离。
    const points=state.model.positions;
    let fit=0;
    for (let i=0; i<points.length; i+=3) {
      const u=points[i],v=points[i+1],w=points[i+2]-origin[2];
      const depth=u*z[0]+v*z[1]+w*z[2];
      const scale=Math.max(Math.abs(u*x[0]+v*x[1])/(.855*aspect),Math.abs(u*y[0]+v*y[1]+w*y[2])/.845);
      fit=Math.max(fit,depth+focal*scale);
    }
    const spread=state.kit?state.spread:0;
    const rise=spread*state.model.span*.045;
    const distance=Math.max(state.model.span*.295,fit*(1.+spread*.744)/state.zoom);
    return {x,y,z,aspect,focal,distance,target:vec(state.target,rise,[0,0,1])};
  }
  function install(root) {
    const q=s=>root.querySelector(s);
    const canvas=q("canvas"), fallback=q(".orbit-fallback");
    const panels=[...root.querySelectorAll("[data-building]")];
    const modes=[...root.querySelectorAll("[data-mode]")];
    const kit=q(".orbit-kit"), range=kit.querySelector("input");
    const steps=[...kit.querySelectorAll("[data-phase]")];
    const button=k=>q('[data-control="'+k+'"]');
    const status=q(".orbit-status");
    const spinButton=button("spin"), fullButton=button("full");
    const state={zoom:1, yaw:0, pitch:0, model:null, target:[0,0,0], wire:false, spin:false, kit:false, phase:4, spread:Number(range.value)/100};
    let current=q('[data-building][aria-pressed=true]'), loaded=null, visible=false;
    let gl=null, engine=null, loadId=0, pending=null, blocked=false, lost=false;
    let frame=0, prevTime=0, activeScript=null;
    const pointers=new Map();
    function notify(message,retry=false) {
      status.hidden=!message;
      status.querySelector("span").textContent=message;
      button("retry").hidden=!retry;
    }
    function spin(on) {
      state.spin=on;
      spinButton.setAttribute("aria-pressed",String(on));
      spinButton.querySelector("span").textContent=on?"暂停":"旋转";
      spinButton.title=on?"暂停旋转":"自动旋转";
      spinButton.setAttribute("aria-label",spinButton.title);
      prevTime=0;
      draw();
    }
    function request() {
      if (!frame && engine && visible && !lost && !document.hidden) frame=requestAnimationFrame(paint);
    }
    function draw() { request(); }
    function paint(time) {
      frame=0;
      if (!visible || !engine || lost || document.hidden) return;
      if (state.spin) {
        if(prevTime) state.yaw+=Math.min(80,time-prevTime)*.00027;
        prevTime=time;
      }
      const w=canvas.clientWidth, h=canvas.clientHeight;
      if(!w || !h)return;
      const ratio=Math.min(Math.max(1.25,window.devicePixelRatio||1),2,Math.sqrt(3400000/(w*h)));
      const W=Math.round(w*ratio), H=Math.round(h*ratio);
      if(canvas.width!==W || canvas.height!==H) {canvas.width=W;canvas.height=H;}
      engine.draw(cameraView(state,w/h),state.wire,ratio,state.kit?state.phase:0,state.kit?state.spread:0);
      if(state.spin) request();
    }
    function reset() {
      if (!state.model) return;
      state.target=state.model.center.slice();
      state.yaw=Number(loaded.dataset.azimuth)*radians;
      state.pitch=14*radians;
      state.zoom=1;
      spin(false);
    }
    function identify(b) {
      const label=b.textContent.trim();
      q(".orbit-info strong").textContent=label;
      q(".orbit-info span").textContent=Number(b.dataset.quads).toLocaleString("en-US")+" 四边面";
      kit.hidden=!(state.kit && b===loaded && state.model?.kit && !canvas.hidden);
      if (!kit.hidden) {
        const {groups,faces}=state.model.kit;
        const sum=arr=>arr.slice(0,state.phase).reduce((a,n)=>a+n,0);
        const count=sum(faces).toLocaleString("en-US");
        q(".orbit-info span").textContent=sum(groups)+" 件 · "+count+" 四边面";
        for (let i=0;i<4;i++) {
          const step=steps[i];
          step.querySelector("span").textContent=groups[i];
          step.classList.toggle("included",i<state.phase);
          step.setAttribute("aria-pressed",String(i+1===state.phase));
          step.setAttribute("aria-label","第 "+(i+1)+" 步，装入"+step.firstChild.textContent+" "+groups[i]+" 件");
        }
      }
      canvas.setAttribute("aria-label",label+(state.kit?"模块化拼装":state.wire?"四边面线框":"三维白模")+"。方向键旋转，加减键缩放，Home 复位");
    }
    function still(b) {
      const path=root.dataset.folder+"/"+b.dataset.building+"-wire";
      const preview=fallback.querySelector("img");
      preview.src=path+".webp"+root.dataset.query;
      preview.alt=b.textContent.trim()+"四边面线框预览";
      fallback.href=path+"-4k.webp"+root.dataset.query;
      identify(b);
      fallback.hidden=false; canvas.hidden=true; kit.hidden=true;
      q(".orbit-zoom").hidden=q(".orbit-modes").hidden=q(".orbit-actions").hidden=true;
    }
    function show(mode) {
      state.wire=mode==="edges";
      state.kit=mode==="kit";
      for (const b of modes) b.setAttribute("aria-pressed",String(mode===b.dataset.mode));
      if(loaded) identify(loaded);
      draw();
    }
    function readModel(b) {
      return new Promise((resolve,reject)=>{
        const s=document.createElement("script");
        activeScript=s;
        const timer=setTimeout(()=>end(null),30000);
        function end(payload) {
          clearTimeout(timer);
          s.remove();
          if(s===activeScript) activeScript=null;
          if(payload) resolve(payload);
          else reject(Error("读取模型失败"));
        }
        s.addEventListener("quad-data", e=>end(e.detail),{once:true});
        s.addEventListener("error",()=>end(null),{once:true});
        s.addEventListener("cancel",()=>end(null),{once:true});
        s.async=true;
        s.src=b.dataset.path;
        document.head.append(s);
      });
    }
    async function load(b,force=false) {
      if(!visible || lost || (!force && pending===b))return;
      const id=++loadId;
      activeScript?.dispatchEvent(new Event("cancel"));
      pending=b;
      if(b===loaded && engine && !force) {
        pending=null; notify(""); canvas.hidden=false; fallback.hidden=true;
        q(".orbit-zoom").hidden=q(".orbit-modes").hidden=q(".orbit-actions").hidden=false;
        identify(b); root.setAttribute("aria-busy","false"); draw(); return;
      }
      try {
        if (!gl && !blocked) {
          gl=canvas.getContext("webgl2",{alpha:true,antialias:true,premultipliedAlpha:true,powerPreference:"low-power"});
          blocked=!gl || !window.DecompressionStream;
        }
        if(blocked) {
          still(b);
          notify("当前浏览器无法显示 3D，点击查看 4K 线框");
          q(".orbit-help span").textContent="当前显示静态线框。";
          return;
        }
        notify("正在加载"+b.textContent.trim()+"…");
        root.setAttribute("aria-busy","true");
        const encoded=await readModel(b);
        if(id!==loadId)return;
        const model=await unpack(encoded, Number(b.dataset.quads));
        if(id!==loadId || lost)return;
        attachKit(model,b.dataset.kit);
        const next=renderer(canvas,gl,model);
        engine?.release();
        engine=next; state.model=model; loaded=b;
        root.dataset.rendered=b.dataset.building;
        canvas.hidden=false; fallback.hidden=true;
        q(".orbit-zoom").hidden=q(".orbit-modes").hidden=q(".orbit-actions").hidden=false;
        identify(b); notify("");
        reset();
      } catch (err) {
        if(id!==loadId)return;
        console.warn("3D 视图",err.message);
        still(b);
        notify("模型暂时无法打开，已切换到静态线框",true);
      } finally {
        if(id===loadId){pending=null;root.setAttribute("aria-busy","false");}
      }
    }
    function select(b,sync=true) {
      if(!b)return;
      current=b;
      panels.forEach(p=>p.setAttribute("aria-pressed",String(b===p)));
      if(!fallback.hidden) still(b);
      if(visible)load(b);
      if(sync) root.dispatchEvent(new CustomEvent("compare-view-change",{
        bubbles:true,detail:{group:root.dataset.sync,view:b.dataset.building}
      }));
    }
    document.addEventListener("compare-view-change",event=>{
      if(event.target===root || event.detail.group!==root.dataset.sync)return;
      const b=panels.find(a=>a.dataset.building===event.detail.view);
      if(b && b!==current)select(b,false);
    });
    panels.forEach(b=>b.addEventListener("click",()=>select(b)));
    q(".orbit-list").hidden=false;
    modes.forEach(b=>b.addEventListener("click",()=>show(b.dataset.mode)));
    button("retry").addEventListener("click",()=>load(current,true));
    spinButton.addEventListener("click",()=>spin(!state.spin));
    button("reset").addEventListener("click",()=>{
      state.phase=4; range.value="34"; state.spread=.34;
      if(loaded) identify(loaded);
      reset();
    });
    steps.forEach(b=>b.addEventListener("click",()=>{
      if(!loaded)return;
      state.phase=Number(b.dataset.phase);
      identify(loaded); draw();
    }));
    range.addEventListener("input",()=>{
      state.spread=Number(range.value)/100;
      draw();
    });
    function full(active) {
      root.classList.toggle("orbit-expanded",active);
      fullButton.setAttribute("aria-pressed",String(active));
      fullButton.title=active?"退出全屏":"全屏";
      fullButton.setAttribute("aria-label",fullButton.title);
      fullButton.querySelector("span").textContent=fullButton.title;
      draw();
    }
    root.addEventListener("fullscreenchange",()=>full(document.fullscreenElement===root));
    fullButton.addEventListener("click",async()=>{
      if(document.fullscreenElement===root)return document.exitFullscreen();
      if(root.classList.contains("orbit-expanded"))return full(false);
      if(document.fullscreenEnabled) {
        try { await root.requestFullscreen(); return; }
        catch { /* iOS 等浏览器允许使用铺满页面的降级方式。 */ }
      }
      full(true);
    });
    document.addEventListener("keydown",e=>{
      if(e.key==="Escape" && root.classList.contains("orbit-expanded") && !document.fullscreenElement)full(false);
    });
    function orbit(dx,dy) {
      state.yaw-=dx;
      state.pitch=clamp(state.pitch+dy,-1.48,1.49);
      draw();
    }
    function pan(dx,dy) {
      if(!state.model)return;
      const c=cameraView(state,canvas.clientWidth/canvas.clientHeight);
      const speed=2*c.distance/(canvas.clientHeight*c.focal);
      state.target=vec(vec(state.target,-dx*speed,c.x),dy*speed,c.y)
        .map((v,i)=>clamp(v,state.model.center[i]-state.model.span*.4,state.model.center[i]+state.model.span*.4));
      draw();
    }
    function zoomBy(r) { state.zoom=clamp(state.zoom*r,.55,8); draw(); }
    button("in").addEventListener("click",()=>zoomBy(1.24));
    button("out").addEventListener("click",()=>zoomBy(1/1.24));
    canvas.addEventListener("dblclick",reset);
    canvas.addEventListener("contextmenu",e=>e.preventDefault());
    canvas.addEventListener("pointerdown",e=>{
      if(!state.model)return;
      canvas.focus({preventScroll:true});
      canvas.setPointerCapture(e.pointerId);
      pointers.set(e.pointerId,[e.clientX,e.clientY]);
      spin(false);
    });
    canvas.addEventListener("pointermove",e=>{
      const start=pointers.get(e.pointerId);
      if(!start || !state.model)return;
      const x=e.clientX,y=e.clientY,dx=x-start[0],dy=y-start[1];
      if(pointers.size===2) {
        const other=[...pointers].find(([id])=>id!==e.pointerId)[1];
        const before=Math.hypot(start[0]-other[0],start[1]-other[1]);
        const after=Math.hypot(x-other[0],y-other[1]);
        if(Math.min(before,after)>8) zoomBy(after/before);
        pan(dx/2,dy/2);
      } else if(e.shiftKey || (e.buttons&6))pan(dx,dy);
      else orbit(dx*5/canvas.clientWidth,dy*2.8/canvas.clientHeight);
      pointers.set(e.pointerId,[x,y]);
    });
    for(const name of ["pointerup","pointercancel","lostpointercapture"]) {
      canvas.addEventListener(name,e=>pointers.delete(e.pointerId));
    }
    canvas.addEventListener("wheel",e=>{
      if(!root.contains(document.activeElement) && !root.classList.contains("orbit-expanded"))return;
      if(e.ctrlKey || e.metaKey)return;
      e.preventDefault();
      zoomBy(Math.exp(-clamp(e.deltaY*(e.deltaMode?16:1),-180,180)*.00155));
    },{passive:false});
    canvas.addEventListener("keydown",e=>{
      if(e.ctrlKey || e.metaKey || e.altKey)return;
      const actions={ArrowLeft:()=>orbit(.14,0),ArrowRight:()=>orbit(-.14,0),
        ArrowUp:()=>orbit(0,.105),ArrowDown:()=>orbit(0,-.105),Home:reset,
        "+":()=>zoomBy(1.18),"=":()=>zoomBy(1.18),"-":()=>zoomBy(1/1.18)," ":()=>spin(!state.spin)};
      if(Object.hasOwn(actions,e.key)){e.preventDefault();actions[e.key]();}
    });
    canvas.addEventListener("webglcontextlost",e=>{
      e.preventDefault(); lost=true; engine=null; ++loadId; pending=null;
      still(current); notify("显卡上下文恢复后将重新载入",false);
    });
    canvas.addEventListener("webglcontextrestored",()=>{lost=false;load(current,true);});
    document.addEventListener("visibilitychange",()=>{prevTime=0;draw();});
    new ResizeObserver(draw).observe(q(".orbit-viewport"));
    new IntersectionObserver(entries=>{
      visible=entries[entries.length-1].isIntersecting;
      if(visible) {prevTime=0;load(current);draw();}
    },{rootMargin:"120px 0px"}).observe(root);
  }
  document.querySelectorAll("[data-orbit-viewer]").forEach(install);
})();
