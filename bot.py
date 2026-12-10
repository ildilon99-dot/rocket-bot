<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no">
  <title>Rocket Stars</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; font-family: sans-serif; }
    body { background: radial-gradient(circle at 50% 0%, #1e264f 0%, #0a0e27 80%); color: #fff; height: 100vh; display: flex; flex-direction: column; overflow: hidden; }
    .header { display: flex; justify-content: space-between; align-items: center; padding: 15px; background: rgba(0,0,0,0.4); border-bottom: 1px solid rgba(255,255,255,0.1); }
    .balance-box { font-size: 14px; color: #9ca3af; display: flex; align-items: center; gap: 10px; }
    .balance-val { font-size: 22px; font-weight: bold; color: #facc15; }
    .btn-promo { background: #facc15; color: #0a0e27; border: none; padding: 8px 12px; border-radius: 10px; font-weight: bold; cursor: pointer; font-size: 12px; }
    .nav { display: flex; background: rgba(0,0,0,0.6); }
    .nav-btn { flex: 1; padding: 15px; text-align: center; background: none; border: none; color: #9ca3af; font-weight: bold; font-size: 14px; cursor: pointer; border-bottom: 3px solid transparent; }
    .nav-btn.active { color: #fff; border-bottom: 3px solid #4ade80; }
    .page { flex: 1; display: none; flex-direction: column; padding: 15px; overflow-y: auto; }
    .page.active { display: flex; animation: fadeIn 0.3s; }
    @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }

    /* Ракетка */
    .game-area { flex: 1; position: relative; display: flex; flex-direction: column; align-items: center; justify-content: center; }
    .rocket-wrapper { position: absolute; bottom: 20%; transition: transform 0.1s linear; display: flex; flex-direction: column; align-items: center; }
    .rocket { font-size: 80px; line-height: 1; }
    .flame { width: 20px; height: 40px; background: linear-gradient(to bottom, #facc15, #ef4444); border-radius: 50% 50% 20% 20%; margin-top: -10px; animation: flicker 0.1s infinite alternate; opacity: 0.8; }
    @keyframes flicker { 0% { transform: scaleY(1); opacity: 0.8; } 100% { transform: scaleY(1.3); opacity: 1; } }
    .multiplier { font-size: 80px; font-weight: 900; color: #4ade80; text-shadow: 0 0 30px rgba(74, 222, 128, 0.6); z-index: 10; transition: color 0.2s, transform 0.1s; }
    .multiplier.crashed { color: #ef4444; text-shadow: 0 0 30px rgba(239, 68, 68, 0.8); transform: scale(1.1); }
    .status-text { font-size: 16px; color: #9ca3af; margin-top: 10px; z-index: 10; }
    .controls { padding: 15px; background: rgba(0,0,0,0.5); border-radius: 20px 20px 0 0; display: flex; flex-direction: column; gap: 10px; margin-top: auto; }
    .input-row { display: flex; gap: 10px; }
    .bet-input { flex: 1; padding: 15px; font-size: 18px; font-weight: bold; text-align: center; background: #1a1f3a; border: 2px solid #333; border-radius: 12px; color: #fff; outline: none; }
    .max-btn { padding: 0 20px; background: #2a2f5a; border: none; border-radius: 12px; color: #fff; font-weight: bold; cursor: pointer; }
    .main-btn { width: 100%; padding: 20px; border: none; border-radius: 14px; font-size: 18px; font-weight: bold; color: #0a0e27; cursor: pointer; text-transform: uppercase; transition: transform 0.1s; }
    .btn-start { background: linear-gradient(135deg, #4ade80, #22c55e); }
    .btn-cash { background: linear-gradient(135deg, #facc15, #eab308); }
    .main-btn:disabled { opacity: 0.3; }

    /* Кейсы */
    .case-item { background: #1a1f3a; border-radius: 15px; padding: 20px; text-align: center; border: 2px solid #333; cursor: pointer; transition: transform 0.2s; }
    .case-item:active { transform: scale(0.98); }
    .case-img { width: 100%; max-height: 200px; object-fit: contain; margin-bottom: 15px; border-radius: 15px; }
    .case-title { font-size: 20px; font-weight: bold; margin-bottom: 5px; }
    .case-price { font-size: 16px; color: #facc15; }
    .case-modal { display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.9); flex-direction: column; z-index: 150; padding: 20px; overflow-y: auto; }
    .case-modal-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
    .close-case { background: #333; color: #fff; border: none; padding: 8px 15px; border-radius: 10px; cursor: pointer; font-weight: bold; }
    .prizes-grid { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 10px; margin-bottom: 20px; }
    .prize-card { background: #1a1f3a; padding: 10px; border-radius: 10px; text-align: center; border: 1px solid #333; display: flex; flex-direction: column; align-items: center; justify-content: center; }
    .prize-img { width: 60px; height: 60px; object-fit: contain; margin-bottom: 5px; font-size: 40px; display: flex; align-items: center; justify-content: center; border-radius: 10px; overflow: hidden; }
    .prize-img img { width: 100%; height: 100%; object-fit: contain; }
    .prize-name { font-size: 10px; color: #9ca3af; }
    .prize-price { font-size: 12px; color: #facc15; font-weight: bold; }
    .btn-open-case { width: 100%; padding: 20px; background: #4ade80; color: #0a0e27; border: none; border-radius: 14px; font-size: 18px; font-weight: bold; cursor: pointer; margin-top: auto; }

    /* Инвентарь */
    .inv-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
    .inv-item { background: #1a1f3a; border-radius: 15px; padding: 15px; text-align: center; border: 1px solid #333; display: flex; flex-direction: column; align-items: center; animation: popIn 0.3s; }
    @keyframes popIn { from { transform: scale(0.8); opacity: 0; } to { transform: scale(1); opacity: 1; } }
    .inv-img { width: 70px; height: 70px; object-fit: contain; margin-bottom: 10px; font-size: 50px; display: flex; align-items: center; justify-content: center; border-radius: 10px; overflow: hidden; }
    .inv-img img { width: 100%; height: 100%; object-fit: contain; }
    .inv-name { font-size: 14px; font-weight: bold; margin-bottom: 5px; }
    .inv-actions { display: flex; flex-direction: column; gap: 8px; width: 100%; margin-top: 10px; }
    .btn-sell { background: #facc15; color: #0a0e27; border: none; padding: 8px; border-radius: 8px; font-weight: bold; font-size: 12px; cursor: pointer; }
    .btn-withdraw { background: #333; color: #fff; border: none; padding: 8px; border-radius: 8px; font-weight: bold; font-size: 12px; cursor: pointer; }

    /* Рулетка */
    .roulette-modal { display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.95); justify-content: center; align-items: center; flex-direction: column; z-index: 200; }
    .roulette-box { width: 80%; max-width: 300px; height: 100px; background: #1a1f3a; border-radius: 10px; overflow: hidden; position: relative; border: 2px solid #facc15; }
    .roulette-track { display: flex; transition: transform 4s cubic-bezier(0.1, 0.7, 0.1, 1); height: 100%; align-items: center; }
    .roulette-item { min-width: 100px; display: flex; justify-content: center; align-items: center; font-size: 50px; font-weight: bold; }
    .roulette-item img { width: 60px; height: 60px; object-fit: contain; }
    .roulette-pointer { position: absolute; top: 0; left: 50%; transform: translateX(-50%); width: 4px; height: 100%; background: #ef4444; z-index: 10; }

    /* Модалка */
    .modal { display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.8); justify-content: center; align-items: center; z-index: 100; }
    .modal-content { background: #1a1f3a; padding: 20px; border-radius: 20px; width: 80%; max-width: 300px; text-align: center; }
    .modal-input { width: 100%; padding: 12px; font-size: 18px; border-radius: 10px; border: 1px solid #333; background: #0a0e27; color: #fff; text-align: center; text-transform: uppercase; margin: 15px 0; outline: none; }
    .modal-btn { width: 100%; padding: 12px; border-radius: 10px; border: none; background: #4ade80; color: #0a0e27; font-weight: bold; font-size: 16px; cursor: pointer; }
  </style>
</head>
<body>

  <div class="header">
    <div class="balance-box">Баланс: <span class="balance-val" id="bal">...</span> ⭐</div>
    <button class="btn-promo" onclick="topup()" style="background: #38bdf8; color: #fff;">+ Пополнить</button>
  </div>

  <div class="nav">
    <button class="nav-btn active" onclick="switchPage('game', this)">🚀 Ракетка</button>
    <button class="nav-btn" onclick="switchPage('cases', this)">📦 Кейсы</button>
    <button class="nav-btn" onclick="switchPage('inv', this)">🎒 Инвентарь</button>
  </div>

  <div id="page-game" class="page active">
    <div class="game-area">
      <div class="rocket-wrapper" id="rocketWrapper">
        <div class="flame" id="flame"></div>
        <div class="rocket">🚀</div>
      </div>
      <div class="multiplier" id="mult">x1.00</div>
      <div class="status-text" id="status">Загрузка...</div>
    </div>
    <div class="controls">
      <div class="input-row">
        <input type="number" id="bet" class="bet-input" value="10" min="10">
        <button class="max-btn" onclick="setMax()">MAX</button>
      </div>
      <button class="main-btn btn-start" id="btnStart" onclick="start()" disabled>ЗАПУСТИТЬ 🚀</button>
      <button class="main-btn btn-cash" id="btnCash" onclick="cashout()" disabled>ЗАБРАТЬ 💰</button>
    </div>
  </div>

  <div id="page-cases" class="page">
    <div class="case-item" onclick="openCaseInfo()">
      <img src="IMG_20261208_193930_799.jpg" class="case-img" onerror="this.src='https://via.placeholder.com/200x200/1a1f3a/ffffff?text=CASE'">
      <div class="case-title">Стартовый кейс</div>
      <div class="case-price">Цена: 10 ⭐</div>
    </div>
  </div>

  <div id="page-inv" class="page">
    <div id="inventoryList" class="inv-grid">
      <div style="text-align:center; color:#9ca3af; grid-column: 1/-1;" id="emptyInv">Инвентарь пуст</div>
    </div>
  </div>

  <div id="caseModal" class="case-modal">
    <div class="case-modal-header">
      <h2>Стартовый кейс</h2>
      <button class="close-case" onclick="closeCaseInfo()">Закрыть</button>
    </div>
    <div class="prizes-grid" id="prizesGrid"></div>
    <button class="btn-open-case" onclick="startCaseOpening()">Открыть за 10 ⭐</button>
  </div>

  <div id="rouletteModal" class="roulette-modal">
    <h2 style="margin-bottom:20px;">Открываем кейс...</h2>
    <div class="roulette-box">
      <div class="roulette-track" id="rouletteTrack"></div>
      <div class="roulette-pointer"></div>
    </div>
    <button id="closeRoulette" style="display:none; margin-top:20px; padding:15px 30px; background:#4ade80; color:#0a0e27; border:none; border-radius:10px; font-weight:bold; font-size:18px;" onclick="finishRoulette()">Забрать</button>
  </div>

  <script>
    const tg = window.Telegram?.WebApp;
    if (tg) { tg.ready(); tg.expand(); }

    // --- НАСТРОЙКИ SUPABASE ---
    const SUPABASE_URL = "https://amlwmkyyhbvicapfdhnz.supabase.co";
    const SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImFtbHdta3l5aGJ2aWNhcGZkaG56Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTY3NDY0MTcsImV4cCI6MjExMjMyMjQxN30.GD50lyxSETeIR07S-npqX8188z2WBWjc57yjFLoGeCg";

    let balance = 0;
    let inventory = [];
    let currentBet = 0, multiplier = 1.0, gameActive = false, gameTimer = null, crashPoint = 0, rocketPos = 0;
    let userId = null;

    try {
        if (tg && tg.initDataUnsafe && tg.initDataUnsafe.user) {
            userId = tg.initDataUnsafe.user.id;
        }
    } catch(e) {}

    if (!userId) userId = 123456789;

    // --- ЗАПРОСЫ К БАЗЕ ---
    async function sbRequest(table, method = "GET", payload = null, params = "") {
        const url = `${SUPABASE_URL}/rest/v1/${table}${params ? '?' + params : ''}`;
        const headers = {
            "apikey": SUPABASE_KEY,
            "Authorization": `Bearer ${SUPABASE_KEY}`,
            "Content-Type": "application/json",
            "Prefer": "return=representation"
        };
        const options = { method, headers };
        if (payload) options.body = JSON.stringify(payload);
        const res = await fetch(url, options);
        if (res.status === 204) return [];
        return await res.json();
    }

    // --- ЗАГРУЗКА БАЛАНСА ---
    async function loadData() {
        try {
            let res = await sbRequest("users", "GET", null, `user_id=eq.${userId}`);
            if (res && res.length > 0) {
                balance = res[0].balance || 0;
            } else {
                await sbRequest("users", "POST", { user_id: userId, balance: 0 });
                balance = 0;
            }
            updateUI();
            document.getElementById('btnStart').disabled = false;
            document.getElementById('status').innerText = 'Готов к игре!';
        } catch(e) {
            document.getElementById('status').innerText = 'Готов к игре!';
            document.getElementById('btnStart').disabled = false;
        }
    }

    function updateUI() {
        document.getElementById('bal').innerText = balance;
    }

    loadData();

    // --- ПОПОЛНЕНИЕ (ПЕРЕХОД В БОТА) ---
    function topup() {
        if (tg) {
            tg.openTelegramLink("https://t.me/RocketStarsGame_bot");
            tg.close();
        }
    }

    // --- НАВИГАЦИЯ ---
    function switchPage(pageId, btn) {
        document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
        document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
        document.getElementById('page-' + pageId).classList.add('active');
        btn.classList.add('active');
    }

    // --- РАКЕТКА ---
    function setMax() { document.getElementById('bet').value = balance; }

    async function start() {
        if (gameActive) return;
        let betVal = parseInt(document.getElementById('bet').value);
        if (isNaN(betVal) || betVal < 10) { document.getElementById('status').innerText = '❌ Мин. ставка 10'; return; }
        if (betVal > balance) { document.getElementById('status').innerText = '❌ Мало монет'; return; }

        balance -= betVal;
        updateUI();
        await sbRequest("users", "PATCH", { balance: balance }, `user_id=eq.${userId}`);

        currentBet = betVal;
        gameActive = true; multiplier = 1.0; rocketPos = 0;
        crashPoint = Math.max(1.01, (0.96 / (1 - Math.random())));

        document.getElementById('btnStart').disabled = true;
        document.getElementById('btnCash').disabled = false;
        document.getElementById('mult').className = 'multiplier';
        document.getElementById('mult').innerText = 'x1.00';
        document.getElementById('status').innerText = 'Ракета в полете...';
        
        let rw = document.getElementById('rocketWrapper');
        rw.style.transform = 'translateY(0)';
        document.getElementById('flame').style.display = 'block';

        gameTimer = setInterval(() => {
            multiplier += 0.02 + (multiplier * 0.005);
            document.getElementById('mult').innerText = 'x' + multiplier.toFixed(2);
            rocketPos += 2;
            rw.style.transform = `translateY(-${Math.min(rocketPos, 200)}px)`;
            if (multiplier >= crashPoint) crash();
        }, 100);
    }

    async function cashout() {
        if (!gameActive) return;
        clearInterval(gameTimer); gameActive = false;
        let winAmount = Math.floor(currentBet * multiplier);
        balance += winAmount;
        updateUI();
        await sbRequest("users", "PATCH", { balance: balance }, `user_id=eq.${userId}`);
        
        document.getElementById('btnStart').disabled = false;
        document.getElementById('btnCash').disabled = true;
        document.getElementById('status').innerText = `✅ Забрано x${multiplier.toFixed(2)} (+${winAmount})`;
        document.getElementById('flame').style.display = 'none';
        document.getElementById('rocketWrapper').style.transform = 'translateY(0)';
    }

    function crash() {
        clearInterval(gameTimer); gameActive = false;
        document.getElementById('mult').className = 'multiplier crashed';
        document.getElementById('mult').innerText = 'x' + multiplier.toFixed(2) + ' 💥';
        document.getElementById('status').innerText = `💥 Взрыв! Потеряно ${currentBet}`;
        
        document.getElementById('btnStart').disabled = false;
        document.getElementById('btnCash').disabled = true;
        document.getElementById('flame').style.display = 'none';
        document.getElementById('rocketWrapper').style.transform = 'translateY(0)';
        
        setTimeout(() => {
            if (!gameActive) {
                document.getElementById('mult').className = 'multiplier';
                document.getElementById('mult').innerText = 'x1.00';
            }
        }, 2000);
    }

    // --- КЕЙСЫ ---
    const ICE_CREAM_IMG = "Screenshot_2026-12-08-18-56-01-742_org.telegram.messenger-edit.jpg";
    const BEAR_IMG = "1000063689-no-bg-preview (carve.photos).png";
    const HEART_IMG = "1000063684-no-bg-preview (carve.photos).png";

    const CASE_PRIZES = [
      { name: "Ice Cream", emoji: "🍦", price: 460, img: ICE_CREAM_IMG },
      { name: "Snowman", emoji: "☃️", price: 463, img: "" },
      { name: "Christmas Tree", emoji: "🎄", price: 474, img: "" },
      { name: "Cake", emoji: "🎂", price: 507, img: "" },
      { name: "Bear", emoji: "🧸", price: 632, img: "" },
      { name: "Rose", emoji: "🌹", price: 409, img: "" },
      { name: "Heart", emoji: "💖", price: 411, img: "" },
      { name: "Ring", emoji: "💍", price: 411, img: "" },
      { name: "Flower", emoji: "🌸", price: 381, img: "" },
      { name: "Turtle", emoji: "🐢", price: 389, img: "" },
      { name: "Мишка (обычный)", emoji: "🧸", price: 15, img: BEAR_IMG }, 
      { name: "Роза (обычная)", emoji: "🌹", price: 25, img: "" },
      { name: "Сердечко (обычное)", emoji: "💖", price: 15, img: HEART_IMG },
      { name: "Звезды (1-5)", emoji: "⭐", price: 0, img: "" }
    ];

    let currentPrize = null;

    function openCaseInfo() {
      let grid = document.getElementById('prizesGrid');
      grid.innerHTML = '';
      CASE_PRIZES.forEach(prize => {
        let el = document.createElement('div');
        el.className = 'prize-card';
        let content = prize.img ? `<div class="prize-img"><img src="${prize.img}" onerror="this.style.display='none'; this.parentElement.innerHTML='${prize.emoji}';"></div>` : `<div class="prize-img">${prize.emoji}</div>`;
        el.innerHTML = `${content}<div class="prize-name">${prize.name}</div>${prize.price > 0 ? `<div class="prize-price">${prize.price} ⭐</div>` : ''}`;
        grid.appendChild(el);
      });
      document.getElementById('caseModal').style.display = 'flex';
    }

    function closeCaseInfo() { document.getElementById('caseModal').style.display = 'none'; }

    async function startCaseOpening() {
      if (balance < 10) { alert("❌ Недостаточно монет для открытия!"); return; }
      balance -= 10; 
      updateUI();
      await sbRequest("users", "PATCH", { balance: balance }, `user_id=eq.${userId}`);
      
      closeCaseInfo();

      let rand = Math.random() * 100;
      if (rand < 89) {
        let stars = Math.floor(Math.random() * 5) + 1;
        currentPrize = { name: "Звезды", emoji: "⭐", price: stars, img: "" };
      } else if (rand < 99) {
        let r = Math.random();
        if (r < 0.33) currentPrize = { name: "Мишка (обычный)", emoji: "🧸", price: 15, img: BEAR_IMG };
        else if (r < 0.66) currentPrize = { name: "Роза (обычная)", emoji: "🌹", price: 25, img: "" };
        else currentPrize = { name: "Сердечко (обычное)", emoji: "💖", price: 15, img: HEART_IMG };
      } else {
        let nftList = CASE_PRIZES.slice(0, 10);
        currentPrize = nftList[Math.floor(Math.random() * nftList.length)];
      }

      document.getElementById('rouletteModal').style.display = 'flex';
      document.getElementById('closeRoulette').style.display = 'none';
      
      let track = document.getElementById('rouletteTrack');
      track.innerHTML = '';
      track.style.transition = 'none';
      track.style.transform = 'translateX(0)';
      
      for (let i = 0; i < 30; i++) {
        let randomItem = CASE_PRIZES[Math.floor(Math.random() * CASE_PRIZES.length)];
        let div = document.createElement('div');
        div.className = 'roulette-item';
        if (randomItem.img) div.innerHTML = `<img src="${randomItem.img}" onerror="this.outerHTML='${randomItem.emoji}'">`;
        else div.innerText = randomItem.emoji;
        track.appendChild(div);
      }
      
      let winDiv = document.createElement('div');
      winDiv.className = 'roulette-item';
      if (currentPrize.img) winDiv.innerHTML = `<img src="${currentPrize.img}" onerror="this.outerHTML='${currentPrize.emoji}'">`;
      else winDiv.innerText = currentPrize.emoji;
      track.appendChild(winDiv);

      setTimeout(() => {
        track.style.transition = 'transform 3.5s cubic-bezier(0.1, 0.7, 0.1, 1)';
        let itemWidth = 100;
        let scrollTo = (track.children.length - 1) * itemWidth - (document.querySelector('.roulette-box').offsetWidth / 2) + (itemWidth / 2);
        track.style.transform = `translateX(-${scrollTo}px)`;
      }, 100);

      setTimeout(() => { document.getElementById('closeRoulette').style.display = 'block'; }, 3700);
    }

    async function finishRoulette() {
      document.getElementById('rouletteModal').style.display = 'none';
      if (currentPrize.name === "Звезды") {
        balance += currentPrize.price;
        updateUI();
        await sbRequest("users", "PATCH", { balance: balance }, `user_id=eq.${userId}`);
        alert(`🎉 Вам выпало ${currentPrize.price} звезд! Они добавлены на баланс.`);
      } else {
        inventory.push(currentPrize);
        saveData();
        renderInventory();
        alert(`🎉 Вам выпал подарок: ${currentPrize.name}! Он добавлен в инвентарь.`);
      }
      currentPrize = null;
    }

    // --- ИНВЕНТАРЬ ---
    function saveData() {
      localStorage.setItem('rocket_inventory', JSON.stringify(inventory));
    }

    function renderInventory() {
      let list = document.getElementById('inventoryList');
      if (inventory.length === 0) {
        list.innerHTML = '<div style="text-align:center; color:#9ca3af; grid-column: 1/-1;" id="emptyInv">Инвентарь пуст</div>';
        return;
      }
      list.innerHTML = '';
      inventory.forEach((item, index) => {
        let el = document.createElement('div');
        el.className = 'inv-item';
        let sellPrice = Math.floor(item.price * 0.93);
        let content = item.img ? `<div class="inv-img"><img src="${item.img}" onerror="this.style.display='none'; this.parentElement.innerHTML='${item.emoji}';"></div>` : `<div class="inv-img">${item.emoji}</div>`;
        el.innerHTML = `
          ${content}
          <div class="inv-name">${item.name}</div>
          <div class="inv-actions">
            <button class="btn-sell" onclick="sellItem(${index}, ${sellPrice})">Продать за ${sellPrice}</button>
            <button class="btn-withdraw" onclick="withdrawItem()">Вывести</button>
          </div>
        `;
        list.appendChild(el);
      });
    }

    async function sellItem(index, price) {
      if (confirm(`Вы уверены, что хотите продать предмет за ${price} монет?`)) {
        inventory.splice(index, 1);
        balance += price;
        updateUI();
        saveData();
        renderInventory();
        await sbRequest("users", "PATCH", { balance: balance }, `user_id=eq.${userId}`);
        alert(`✅ Вы продали предмет за ${price} монет!`);
      }
    }

    function withdrawItem() {
      let el = document.createElement('div');
      el.innerText = "Вывод временно недоступен";
      el.style.color = "#ef4444";
      el.style.fontWeight = "bold";
      el.style.marginTop = "10px";
      el.style.textAlign = "center";
      
      let currentAlert = document.getElementById('withdrawAlert');
      if (currentAlert) currentAlert.remove();
      
      el.id = 'withdrawAlert';
      document.getElementById('page-inv').appendChild(el);
      
      setTimeout(() => { if (el) el.remove(); }, 3000);
    }

    renderInventory();
  </script>
</body>
</html>
