// "Khám phá thêm": nội dung (Việt/Anh, viết cho bé 9 tuổi) và hình 3D minh hoạ cho từng chủ đề.
// Đổi name/desc/fun thì chạy lại tools/gen-narration.py để cập nhật giọng đọc (more-<id>.mp3).
const MORE_GROUPS = [
  {id:'near',  vi:'🏡 Gần nhà mình', en:'🏡 Near home'},
  {id:'stars', vi:'⭐ Cuộc đời ngôi sao', en:'⭐ The life of stars'},
  {id:'far',   vi:'🌀 Xa thật xa', en:'🌀 Far, far away'}
];
const MORE = [
  {id:'dwarf', group:'near', icon:'🔹',
   vi:{name:'Hành tinh lùn', desc:'Hành tinh lùn cũng tròn và bay quanh Mặt Trời, nhưng nhỏ hơn, và trên đường bay của nó còn nhiều thiên thể khác. Nổi tiếng nhất là Sao Diêm Vương: quả cầu bé xíu bên cạnh Trái Đất trong hình.', fun:'Sao Diêm Vương còn nhỏ hơn cả Mặt Trăng của chúng mình!'},
   en:{name:'Dwarf planet', desc:'A dwarf planet is round and goes around the Sun too, but it is smaller, and many other objects share its path. The most famous one is Pluto: the tiny ball next to Earth in the picture.', fun:'Pluto is even smaller than our Moon!'}},
  {id:'asteroid', group:'near', icon:'🪨',
   vi:{name:'Tiểu hành tinh', desc:'Tiểu hành tinh là những tảng đá méo mó bay quanh Mặt Trời. Phần lớn nằm giữa Sao Hỏa và Sao Mộc. Có tảng chỉ bằng ngôi nhà, có tảng rộng hàng trăm km.', fun:'Gộp hết các tảng đá ở đó lại vẫn nhẹ hơn Mặt Trăng!'},
   en:{name:'Asteroid', desc:'Asteroids are lumpy rocks that go around the Sun. Most of them are between Mars and Jupiter. Some are as small as a house, others are hundreds of kilometers wide.', fun:'Put all of those rocks together and they still weigh less than the Moon!'}},
  {id:'comet', group:'near', icon:'☄️',
   vi:{name:'Sao chổi', desc:'Sao chổi là một khối băng và bụi. Khi bay tới gần Mặt Trời, băng nóng lên và biến thành hơi, tạo ra cái đuôi dài hàng triệu km.', fun:'Đuôi sao chổi luôn hướng ra xa Mặt Trời, như mái tóc bay trước gió!'},
   en:{name:'Comet', desc:'A comet is a lump of ice and dust. When it flies near the Sun, the ice warms up and turns into gas, making a tail millions of kilometers long.', fun:'A comet tail always points away from the Sun, like hair blowing in the wind!'}},
  {id:'meteor', group:'near', icon:'🌠',
   vi:{name:'Sao băng', desc:'Sao băng không phải là ngôi sao đâu! Đó là hạt bụi hoặc viên đá nhỏ từ vũ trụ lao rất nhanh vào bầu không khí của Trái Đất, nóng rực lên và phát sáng.', fun:'Nhiều sao băng chỉ nhỏ bằng một hạt cát!'},
   en:{name:'Shooting star', desc:'A shooting star is not a star at all! It is a bit of dust or a small rock from space that rushes into the air around Earth, gets very hot and glows.', fun:'Many shooting stars are only as big as a grain of sand!'}},
  {id:'nebula', group:'stars', icon:'🌸',
   vi:{name:'Tinh vân', desc:'Tinh vân là đám mây khí và bụi khổng lồ trong vũ trụ. Ở nhiều tinh vân, khí tụ lại thành từng khối, nóng dần lên rồi trở thành những ngôi sao mới.', fun:'Tinh vân giống như nhà trẻ của các ngôi sao!'},
   en:{name:'Nebula', desc:'A nebula is a giant cloud of gas and dust in space. In many nebulas the gas gathers into clumps, gets hotter and hotter, and turns into new stars.', fun:'A nebula is like a nursery for baby stars!'}},
  {id:'browndwarf', group:'stars', icon:'🟤',
   vi:{name:'Sao lùn nâu', desc:'Sao lùn nâu nặng hơn hành tinh, nhưng chưa đủ nặng để sáng rực như một ngôi sao. Nó chỉ âm ấm và tỏa ánh sáng đỏ rất mờ.', fun:'Sao lùn nâu chỉ to gần bằng Sao Mộc, nhưng nặng gấp mấy chục lần!'},
   en:{name:'Brown dwarf', desc:'A brown dwarf is heavier than a planet, but not heavy enough to shine brightly like a star. It is just warm and gives off a very dim red light.', fun:'A brown dwarf is about as big as Jupiter, but many times heavier!'}},
  {id:'reddwarf', group:'stars', icon:'🔴',
   vi:{name:'Sao lùn đỏ', desc:'Sao lùn đỏ là ngôi sao nhỏ, mờ và mát hơn Mặt Trời. Đây là loại sao có nhiều nhất. Nó dùng nhiên liệu rất tiết kiệm nên sống cực kỳ lâu. Trong hình, nó nằm cạnh Mặt Trời.', fun:'Ngôi sao gần Mặt Trời nhất cũng là một sao lùn đỏ!'},
   en:{name:'Red dwarf', desc:'A red dwarf is a star that is smaller, dimmer and cooler than the Sun. It is the most common kind of star. It uses its fuel very slowly, so it lives for a very long time. Here it is next to the Sun.', fun:'The closest star to the Sun is a red dwarf too!'}},
  {id:'redgiant', group:'stars', icon:'🎈',
   vi:{name:'Sao khổng lồ đỏ', desc:'Khi một ngôi sao như Mặt Trời già đi, nó phình to ra và chuyển sang màu đỏ. Chấm vàng nhỏ xíu bên cạnh là Mặt Trời của chúng mình bây giờ.', fun:'Khoảng 5 tỷ năm nữa Mặt Trời cũng sẽ như thế. Còn lâu lắm, em đừng lo nhé!'},
   en:{name:'Red giant', desc:'When a star like the Sun grows old, it swells up and turns red. The tiny yellow dot beside it is our Sun as it is today.', fun:'The Sun will do this too in about 5 billion years. That is very far away, so do not worry!'}},
  {id:'whitedwarf', group:'stars', icon:'⚪',
   vi:{name:'Sao lùn trắng', desc:'Sau khi phình to, ngôi sao như Mặt Trời thổi bay lớp vỏ bên ngoài. Phần lõi nhỏ và rất nóng còn lại gọi là sao lùn trắng. Nó nguội dần trong hàng tỷ năm.', fun:'Sao lùn trắng chỉ to bằng Trái Đất, nhưng nặng bằng cả một ngôi sao!'},
   en:{name:'White dwarf', desc:'After swelling up, a star like the Sun blows away its outer layers. The small, very hot middle that is left is called a white dwarf. It cools down over billions of years.', fun:'A white dwarf is only as big as Earth, but as heavy as a star!'}},
  {id:'supernova', group:'stars', icon:'💥',
   vi:{name:'Siêu tân tinh', desc:'Những ngôi sao rất nặng thì khác. Cuối đời, chúng nổ tung và sáng rực lên, gọi là siêu tân tinh. Vụ nổ bắn ra các chất để tạo nên những ngôi sao và hành tinh mới.', fun:'Có lúc một vụ nổ sáng bằng cả một thiên hà!'},
   en:{name:'Supernova', desc:'Very heavy stars are different. At the end of their lives they explode and shine very brightly. This is a supernova. It throws out material that can make new stars and planets.', fun:'One explosion can be as bright as a whole galaxy!'}},
  {id:'neutron', group:'stars', icon:'🔦',
   vi:{name:'Sao neutron', desc:'Sau vụ nổ, phần lõi có thể bị ép chặt lại thành sao neutron. Nó chỉ rộng khoảng 20 km, bằng một thành phố, nhưng nặng hơn cả Mặt Trời. Có sao neutron vừa quay vừa chiếu sáng như đèn hải đăng.', fun:'Một thìa nhỏ sao neutron nặng hàng tỷ tấn!'},
   en:{name:'Neutron star', desc:'After the explosion, the middle of the star can be squeezed into a neutron star. It is only about 20 km wide, like a city, but heavier than the Sun. Some spin and shine like a lighthouse.', fun:'One teaspoon of a neutron star weighs billions of tonnes!'}},
  {id:'blackhole', group:'stars', icon:'⚫',
   vi:{name:'Lỗ đen', desc:'Nếu ngôi sao cực kỳ nặng, phần lõi có thể sụp xuống thành lỗ đen. Lỗ đen hút mạnh đến mức ánh sáng rơi vào cũng không thoát ra được. Vòng sáng là khí nóng đang xoay quanh nó.', fun:'Lỗ đen không đi khắp nơi hút mọi thứ đâu. Ở đủ xa thì vẫn an toàn!'},
   en:{name:'Black hole', desc:'If the star is extremely heavy, its middle can collapse into a black hole. It pulls so hard that even light that falls in cannot get out. The bright ring is hot gas swirling around it.', fun:'Black holes do not go around swallowing everything. If you are far enough away, you are safe!'}},
  {id:'milkyway', group:'far', icon:'🌌',
   vi:{name:'Dải Ngân Hà', desc:'Dải Ngân Hà là ngôi nhà lớn của chúng mình. Nó có hơn 100 tỷ ngôi sao xếp thành hình xoắn ốc. Mặt Trời chỉ là một trong số đó: chấm xanh nhấp nháy trong hình cho em biết chỗ của Mặt Trời.', fun:'Ánh sáng phải bay khoảng 100.000 năm mới đi hết Dải Ngân Hà!'},
   en:{name:'The Milky Way', desc:'The Milky Way is our big home. It has more than 100 billion stars in the shape of a spiral. The Sun is just one of them: the blinking green dot shows you where the Sun is.', fun:'Light needs about 100,000 years to cross the Milky Way!'}},
  {id:'galaxies', group:'far', icon:'🌀',
   vi:{name:'Các thiên hà khác', desc:'Ngoài Dải Ngân Hà còn vô số thiên hà khác. Có thiên hà hình xoắn ốc, có thiên hà tròn như quả trứng, có thiên hà chẳng giống hình gì cả.', fun:'Thiên hà Tiên Nữ ở rất xa, nhưng khi trời thật tối em có thể nhìn thấy nó bằng mắt thường!'},
   en:{name:'Other galaxies', desc:'Beyond the Milky Way there are countless other galaxies. Some are spirals, some are round like an egg, and some have no special shape at all.', fun:'The Andromeda galaxy is very far away, but on a really dark night you can see it with just your eyes!'}}
];

// Dựng hình cho một chủ đề. Trả về {group, tick(t)}; t tính bằng giây.
function buildExplore(id, dotTex, loadTex){
  const G = new THREE.Group(), add = (...o) => { G.add(...o); return o[0]; };
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;      // ngẫu nhiên nhưng lần nào cũng giống nhau
  const gauss = () => (rnd() + rnd() + rnd() + rnd() - 2);
  const ball = (r, mat, x = 0, y = 0, z = 0) => { const m = new THREE.Mesh(new THREE.SphereGeometry(r, 48, 32), mat); m.position.set(x, y, z); return m; };
  const lit = (color, tex) => { const m = new THREE.MeshLambertMaterial({color}); if (tex) loadTex(tex, t => { m.map = t; m.color.set(0xffffff); m.needsUpdate = true; }); return m; };
  const flat = (color, tex, tint) => { const m = new THREE.MeshBasicMaterial({color}); if (tex) loadTex(tex, t => { m.map = t; m.color.set(tint || 0xffffff); m.needsUpdate = true; }); return m; };
  const glow = (color, size, opacity, x = 0, y = 0, z = 0) => { const s = new THREE.Sprite(new THREE.SpriteMaterial({map:softTex(), color, transparent:true, opacity, blending:THREE.AdditiveBlending, depthWrite:false})); s.scale.set(size, size, 1); s.position.set(x, y, z); return s; };
  const cloud = (n, size, fn, opacity = 0.9) => {
    const pos = [], col = [], c = new THREE.Color();
    for (let i = 0; i < n; i++){ const [x, y, z, hex] = fn(i); pos.push(x, y, z); c.set(hex); col.push(c.r, c.g, c.b); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
    return new THREE.Points(g, new THREE.PointsMaterial({size, map:dotTex, vertexColors:true, transparent:true, opacity, blending:THREE.AdditiveBlending, depthWrite:false}));
  };
  const rock = (r, color, s0) => {
    const g = new THREE.SphereGeometry(r, 26, 18), p = g.attributes.position;
    for (let i = 0; i < p.count; i++){ const x = p.getX(i)/r, y = p.getY(i)/r, z = p.getZ(i)/r;
      const k = 0.85 + 0.13*Math.sin(2.6*x + s0) + 0.1*Math.sin(3.7*y + 2*z + s0*2) + 0.05*Math.sin(8*z - 5*x + s0) + 0.03*Math.sin(13*y + 9*x);
      p.setXYZ(i, p.getX(i)*k*1.25, p.getY(i)*k*0.85, p.getZ(i)*k); }
    g.computeVertexNormals(); return new THREE.Mesh(g, lit(color));
  };
  const spiral = (n, R, arms, size, tint) => cloud(n, size, i => {
    if (i < n*0.28){ const a = R*0.16; return [gauss()*a*1.2, gauss()*a*0.6, gauss()*a*1.2, '#ffe2b0']; }
    const u = Math.pow(rnd(), 0.7), r = R*(0.12 + 0.88*u), a = (i % arms)/arms*Math.PI*2 + u*5 + gauss()*0.5;
    return [Math.cos(a)*r + gauss()*R*0.03, gauss()*R*0.02, Math.sin(a)*r + gauss()*R*0.03, rnd() < 0.12 ? '#ff9db8' : tint];
  }, 0.8);
  let tick = () => {};

  if (id === 'dwarf'){
    const e = add(ball(1.7, lit(0x4f93d8, 'earth.jpg'), -1.1)), p = add(ball(0.317, lit(0xa58d74), 1.9));      // đúng tỉ lệ 12.742 : 2.377
    tick = t => { e.rotation.y = t*0.25; p.rotation.y = t*0.1; };
  } else if (id === 'asteroid'){
    const rocks = [[1.25,-0.4,0,0],[0.5,2.2,0.9,-1],[0.38,-2.7,-0.9,-0.5],[0.25,1.7,-1.3,0.5],[0.3,-2.2,1.3,-1.5]].map(([r,x,y,z], i) => { const m = rock(r, [0x6f6252,0x64594b,0x756857][i%3], i*2.1); m.position.set(x,y,z); return add(m); });
    tick = t => rocks.forEach((m, i) => { m.rotation.set(t*0.12*(i%2?1:-1), t*(0.18 + i*0.07), 0); });
  } else if (id === 'comet'){
    const c = new THREE.Group(); c.position.set(-1.9, -0.7, 0); add(c);
    const n = rock(0.3, 0x8f98a3, 1); c.add(n, glow(0xbfe6ff, 2.2, 0.9));
    const tail = (count, spread, bend, hex) => cloud(count, 0.14, () => { const u = Math.pow(rnd(), 1.4)*5.4; return [u*0.92, u*0.36 + gauss()*spread*(0.15 + u*0.22) + bend*u*u*0.03, gauss()*spread*(0.15 + u*0.2), hex]; }, 0.38);
    const gas = tail(1500, 0.35, 0, '#6fb7ff'), dust = tail(1500, 0.7, -1, '#ffe6b8'); c.add(gas, dust);
    add(glow(0xffd877, 2.6, 0.9, -4.6, -2.1, -2));                                                          // phía Mặt Trời
    tick = t => { n.rotation.y = t*0.4; gas.material.opacity = 0.38 + 0.06*Math.sin(t*3); };
  } else if (id === 'meteor'){
    add(cloud(260, 0.06, () => [gauss()*6, rnd()*4 - 1, -4 - rnd()*2, '#dfe8ff']));
    const e = ball(9, lit(0x4f93d8, 'earth.jpg'), 0, -10.6, -2); add(e);
    add(new THREE.Mesh(new THREE.SphereGeometry(9.25, 48, 32), new THREE.MeshBasicMaterial({color:0x6fa8e0, transparent:true, opacity:0.18, side:THREE.BackSide, blending:THREE.AdditiveBlending, depthWrite:false})).translateY(-10.6).translateZ(-2));
    const streaks = [0,1,2].map(i => { const g = new THREE.Group(), pts = cloud(90, 0.13, k => [k*0.022, k*0.013, 0, k < 12 ? '#ffffff' : '#ffcf8a'], 0.9); g.add(pts, glow(0xfff2cc, 0.7, 1)); g.userData = {off:i*1.7, x:[2.6,0.4,3.4][i], y:[2.5,2.8,1.7][i], pts}; return add(g); });
    tick = t => { e.rotation.y = t*0.02; for (const g of streaks){ const u = ((t + g.userData.off) % 5.1)/1.5; g.visible = u < 1; g.position.set(g.userData.x - u*3.6, g.userData.y - u*2.1, 0); const o = Math.sin(Math.min(1, u)*Math.PI); g.userData.pts.material.opacity = o; g.children[1].material.opacity = o; } };
  } else if (id === 'nebula'){
    for (let i = 0; i < 70; i++){ const a = rnd()*6.28, r = Math.sqrt(rnd())*2.6; add(glow(['#ff6fae','#8f6bff','#4fb4ff','#ff9a6b'][i%4], 1.1 + rnd()*1.7, 0.16, Math.cos(a)*r*1.35, Math.sin(a)*r*0.75, gauss()*0.8)); }
    const babies = add(cloud(60, 0.16, () => [gauss()*1.7, gauss()*0.9, gauss(), rnd() < 0.5 ? '#ffffff' : '#cfe3ff']));
    const big = [[-0.8,0.3],[0.9,-0.4],[0.3,0.8]].map(([x,y]) => add(glow(0xffffff, 0.6, 0.9, x, y, 0.5)));
    tick = t => { G.rotation.y = Math.sin(t*0.15)*0.35; babies.material.opacity = 0.75 + 0.2*Math.sin(t*2); big.forEach((s, i) => { const k = 0.5 + 0.16*Math.sin(t*1.7 + i*2); s.scale.set(k, k, 1); }); };
  } else if (id === 'browndwarf'){
    const c = document.createElement('canvas'); c.width = 8; c.height = 128; const x = c.getContext('2d');
    for (let y = 0; y < 128; y++){ const k = 0.5 + 0.28*Math.sin(y*0.31) + 0.18*Math.sin(y*0.83 + 1); x.fillStyle = `rgb(${58 + k*62|0},${22 + k*26|0},${20 + k*14|0})`; x.fillRect(0, y, 8, 1); }
    const m = new THREE.MeshLambertMaterial({map:new THREE.CanvasTexture(c), emissive:0x1c0603}), b = ball(1.55, m); b.rotation.z = 0.25; add(glow(0x7a2412, 5.0, 0.4), b); tick = t => { b.rotation.y = t*0.3; };
  } else if (id === 'reddwarf'){
    const s = add(ball(1.75, flat(0xf6c24a, 'sun.jpg'), -1.3)), r = add(ball(0.42, flat(0xe0452a, 'sun.jpg', 0xff5a3a), 2.0));
    add(glow(0xffc24a, 6.2, 0.45, -1.3, 0, -1), glow(0xff3a20, 2.1, 0.7, 2.0, 0, -0.5)); tick = t => { s.rotation.y = t*0.12; r.rotation.y = t*0.3; };
  } else if (id === 'redgiant'){
    const s = add(ball(2.35, flat(0xd9421f, 'sun.jpg', 0xff6a3c), -0.7)); add(glow(0xff4a20, 8.2, 0.6, -0.7, 0, -1.5), ball(0.045, flat(0xffe27a), 2.75), glow(0xffe27a, 0.42, 0.9, 2.75));
    tick = t => { s.rotation.y = t*0.05; const k = 1 + 0.02*Math.sin(t*1.1); s.scale.setScalar(k); };
  } else if (id === 'whitedwarf'){
    const e = add(ball(1.15, lit(0x4f93d8, 'earth.jpg'), -1.8)), w = add(ball(1.1, flat(0xf4f8ff), 1.6)); add(glow(0xbcd6ff, 5.6, 0.85, 1.6, 0, -0.5));
    tick = t => { e.rotation.y = t*0.25; w.material.color.setHSL(0.6, 0.6, 0.95 + 0.03*Math.sin(t*2)); };
  } else if (id === 'supernova'){
    const dirs = []; const shell = add(cloud(2600, 0.11, () => { const v = new THREE.Vector3(gauss(), gauss(), gauss()).normalize().multiplyScalar(0.72 + 0.28*rnd()); dirs.push(v); return [v.x, v.y, v.z, ['#ffd27a','#ff7a4a','#7ab8ff','#ff8fd0'][dirs.length % 4]]; }));
    const core = add(glow(0xffffff, 1, 1)), star = add(ball(0.5, flat(0xffb27a, 'sun.jpg', 0xffa070)));
    tick = t => { const u = (t % 7)/7, boom = Math.max(0, (u - 0.18)/0.82), before = u < 0.18; star.visible = before; star.scale.setScalar(1 + 0.12*Math.sin(t*22)*u*5); shell.visible = !before; shell.scale.setScalar(0.1 + 2.9*Math.pow(boom, 0.55)); shell.material.opacity = Math.min(1, 1.35 - boom*1.15); shell.rotation.y = 0.2*boom;
      const k = before ? 1.8 + u*4 : 1 + 9*Math.exp(-boom*7); core.scale.set(k, k, 1); core.material.opacity = before ? 0.5 : 0.35 + 0.65*Math.exp(-boom*4); };
    tick.sample = 2.6;
  } else if (id === 'neutron'){
    add(cloud(220, 0.06, () => [gauss()*4.5, gauss()*2.6, -3, '#cfdcff']));
    const n = new THREE.Group(); n.rotation.z = 0.35; add(n); const spin = new THREE.Group(); n.add(spin); spin.add(ball(0.42, flat(0xdcecff)));
    const beam = new THREE.Group(); beam.rotation.z = 0.6; spin.add(beam);
    for (const s of [1, -1]) for (const [w, o] of [[0.55, 0.2], [0.28, 0.4]]){ const g = new THREE.ConeGeometry(w, 4.2, 28, 1, true); g.translate(0, -2.1, 0); const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({color:0x8fc4ff, transparent:true, opacity:o, side:THREE.DoubleSide, blending:THREE.AdditiveBlending, depthWrite:false})); if (s > 0) m.rotation.z = Math.PI; beam.add(m); }
    const halo = add(glow(0x9fccff, 2.6, 0.9)); tick = t => { spin.rotation.y = t*2.2; const k = 2.4 + 0.25*Math.sin(t*4.4); halo.scale.set(k, k, 1); };
  } else if (id === 'blackhole'){
    add(cloud(320, 0.06, () => [gauss()*5, gauss()*2.8, -4, '#cfdcff']));
    const tilt = new THREE.Group(); tilt.rotation.x = 0.36; tilt.rotation.z = 0.16; add(tilt);
    const disk = cloud(5200, 0.1, () => { const u = Math.pow(rnd(), 1.5), r = 1.45 + u*1.9, a = rnd()*6.28; return [Math.cos(a)*r, gauss()*0.03, Math.sin(a)*r, u < 0.25 ? '#fff1cf' : u < 0.6 ? '#ffb04a' : '#d9531e']; }, 0.75); tilt.add(disk);
    add(ball(1.0, flat(0x000000)));
    const halo = new THREE.Mesh(new THREE.RingGeometry(1.03, 1.17, 96), new THREE.MeshBasicMaterial({color:0xffd08a, transparent:true, opacity:0.85, side:THREE.DoubleSide, blending:THREE.AdditiveBlending, depthWrite:false})); add(halo);
    tick = t => { disk.rotation.y = -t*0.5; };
  } else if (id === 'milkyway'){
    const g = new THREE.Group(); g.rotation.x = 0.95; add(g); const s = spiral(9000, 3, 4, 0.06, '#a9c8ff'); g.add(s, glow(0xffdca0, 1.9, 0.7));
    const here = glow(0x7dff9a, 0.4, 1, 1.52, 0.05, 0.35); s.add(here);
    tick = t => { s.rotation.y = t*0.05; const k = 0.34 + 0.14*Math.sin(t*4); here.scale.set(k, k, 1); };
  } else if (id === 'galaxies'){
    const put = (o, x, y, z, rx, rz, k) => { const g = new THREE.Group(); g.position.set(x, y, z); g.rotation.set(rx, 0, rz); g.scale.setScalar(k); g.add(o); add(g); return o; };
    const a = put(spiral(4200, 2, 2, 0.055, '#a9c8ff'), -1.7, 0.45, 0, 1.0, 0.4, 0.85), b = put(spiral(2400, 2, 3, 0.05, '#c6b6ff'), 2.4, 1.0, -1.5, 0.5, -0.5, 0.5);
    put(cloud(1500, 0.06, () => [gauss()*0.75, gauss()*0.5, gauss()*0.5, '#ffd9a6'], 0.7), 1.5, -0.9, 0, 0, 0.3, 1);
    put(cloud(500, 0.07, i => [gauss()*0.6 + (i%3)*0.25, gauss()*0.35 - (i%2)*0.25, gauss()*0.3, i%4 ? '#9fd0ff' : '#ff9db8'], 0.7), -2.9, -1.4, -0.5, 0, 0, 0.8);
    add(cloud(140, 0.09, () => [gauss()*5, gauss()*2.8, -4, rnd() < 0.5 ? '#ffd9b0' : '#b9ccff'])); tick = t => { a.rotation.y = t*0.05; b.rotation.y = -t*0.07; };
  }
  return {group:G, tick};
}
let _soft = null;
function softTex(){                               // quầng sáng mềm dùng chung
  if (_soft) return _soft;
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const g = c.getContext('2d'), k = g.createRadialGradient(64,64,0,64,64,64);
  k.addColorStop(0,'rgba(255,255,255,1)'); k.addColorStop(0.25,'rgba(255,255,255,0.55)'); k.addColorStop(0.6,'rgba(255,255,255,0.12)'); k.addColorStop(1,'rgba(255,255,255,0)');
  g.fillStyle = k; g.fillRect(0,0,128,128); return _soft = new THREE.CanvasTexture(c);
}
