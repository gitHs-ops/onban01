# -*- coding: utf-8 -*-
"""온반 注文入力 컨트롤러 内部設計書 생성 — 참조 템플릿(ppos0300) 6시트 형식."""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

FONT = 'ＭＳ Ｐゴシック'
f_title = Font(name=FONT, size=12, bold=True)
f_h     = Font(name=FONT, size=9, bold=True, color='FFFFFF')
f_b     = Font(name=FONT, size=9)
f_bb    = Font(name=FONT, size=9, bold=True)
f_lbl   = Font(name=FONT, size=9, bold=True, color='1F4E4E')

fill_hdr  = PatternFill('solid', fgColor='086266')   # teal
fill_sub  = PatternFill('solid', fgColor='D6E8E7')
fill_meta = PatternFill('solid', fgColor='F0F5F4')
fill_ev   = PatternFill('solid', fgColor='EAF3F2')

thin = Side(style='thin', color='9BB7B6')
border = Border(left=thin, right=thin, top=thin, bottom=thin)
wrap   = Alignment(wrap_text=True, vertical='top')
wrapc  = Alignment(wrap_text=True, vertical='center', horizontal='center')
top    = Alignment(vertical='top', horizontal='left')
center = Alignment(vertical='center', horizontal='center')

wb = Workbook()

def meta_block(ws, title):
    ws['A1'] = title; ws['A1'].font = f_title
    ws['A2'] = 'ID'; ws['B2'] = 'onban0300'; ws['C2'] = '注文入力'
    ws['A3'] = '業務分割（サブシステム名）'; ws['C3'] = 'オンバン注文システム'
    ws['E3'] = '作成日'; ws['F3'] = '2026-06-26'
    ws['G3'] = '作成者'; ws['H3'] = 'キム・ヒョンス'
    for c in ['A2','A3','E3','G3']: ws[c].font = f_lbl
    for c in ['B2','C2','C3','F3','H3']: ws[c].font = f_b
    for r in (2,3):
        for col in range(1,9):
            ws.cell(row=r, column=col).fill = fill_meta

def header_row(ws, r, headers):
    for i, h in enumerate(headers, 1):
        c = ws.cell(row=r, column=i, value=h)
        c.font = f_h; c.fill = fill_hdr; c.border = border; c.alignment = wrapc

def put(ws, r, c, v, font=f_b, al=wrap, fill=None):
    cell = ws.cell(row=r, column=c, value=v)
    cell.font = font; cell.alignment = al; cell.border = border
    if fill: cell.fill = fill
    return cell

def widths(ws, m):
    for col, w in m.items():
        ws.column_dimensions[col].width = w

# ───────────────────── 1. 改版履歴 ─────────────────────
ws = wb.active; ws.title = '改版履歴'
meta_block(ws, '改版履歴')
hr = 5
header_row(ws, hr, ['№','変更日','版','変更内容／改版理由','作成','査閲','承認','備考'])
rows = [
    [1,'2026-06-26','1.0','新規作成（実稼働コード Railway+MySQL+Express+SSE 基準。顧客注文入力コントローラの内部設計）','キム・ヒョンス','','',''],
]
for i, row in enumerate(rows):
    for j, v in enumerate(row, 1):
        put(ws, hr+1+i, j, v, al=top if j==4 else center)
widths(ws, {'A':5,'B':13,'C':6,'D':70,'E':10,'F':8,'G':8,'H':14})
ws.freeze_panes = 'A6'

# ───────────────────── 2. 処理概要 ─────────────────────
ws = wb.create_sheet('処理概要')
meta_block(ws, '処理概要')
ws['A5'] = '機能概要'; ws['A5'].font = f_lbl; ws['A5'].fill = fill_sub
gaiyo = [
 '・購入(メニュー)一覧から当日のメニュー・在庫を表示し、顧客がカートに追加して注文を確定する。',
 '・初期表示：localStorage の deviceId(UUID) で本人識別。設定(口座情報・GAS URL)を取得する。',
 '・明細(カート/注文者情報)：数量(±)・受取方法選択で配送料・合計を即時再計算する(チェック処理相当)。',
 '・注文確定：トランザクションで在庫引当＋orders INSERT、broadcast(order_new)、顧客端末→GAS経由でアルリムトーク送信。',
 '・再注文：編集値で新規注文を生成し、元注文を取消(cancelled)する。元注文の在庫は復元する。',
 '・リアルタイム：SSE(/api/events) 購読 → 500ms デバウンス後に画面再描画。5s 自動再接続。',
 '・現行PGM：server/server.js (Express REST + SSE), onban01.html (顧客SPA)',
]
r = 6
for line in gaiyo:
    put(ws, r, 1, line, al=top); ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=8); r += 1

r += 1
ws.cell(row=r, column=1, value='画面遷移').font = f_lbl; ws.cell(row=r, column=1).fill = fill_sub
ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=8); r += 1
put(ws, r, 1, '[ポータル]──顧客──▶[メニュー一覧#list]──追加──▶[カート#cart]──注文へ──▶[注文者情報#payment]──確定──▶[振込案内]   '
              '／ 上部タブ▶[注文履歴#history]──再注文──▶(新規注文生成＋元注文取消)', al=top)
ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=8); r += 2

ws.cell(row=r, column=1, value='入出力概要').font = f_lbl; ws.cell(row=r, column=1).fill = fill_sub
ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=8); r += 1
header_row(ws, r, ['№','ファイル名','ファイルID','種別','C','R','U','D / 備考']); r += 1
io = [
 [1,'注文(orders)','orders','DB','○','○','○','status更新／取消時はDの代わりにcancelled'],
 [2,'日別メニュー(daily_menus)','daily_menus','DB','','○','○','在庫引当(FOR UPDATE)で減算、取消時に復元'],
 [3,'マスターメニュー(menus)','menus','DB','','○','','オートコンプリート/辞書'],
 [4,'顧客(customers)','customers','DB','○','','','注文時に登録'],
 [5,'設定(settings)','settings','DB','','○','','口座・GAS URL・通知フラグ'],
 [6,'アクセスログ(access_log)','access_log','DB','○','','','POST /api/log'],
 [7,'Solapi(アルリムトーク/SMS)','—','外部','','','','顧客端末→GAS→Solapi (HMAC-SHA256)'],
]
for row in io:
    for j, v in enumerate(row, 1):
        put(ws, r, j, v, al=center if j in (1,4,5,6,7) else top);
    r += 1
widths(ws, {'A':5,'B':24,'C':14,'D':6,'E':4,'F':4,'G':4,'H':40})

# ───────────────────── 3. イベント詳細 ─────────────────────
ws = wb.create_sheet('イベント詳細')
meta_block(ws, 'イベント詳細')
hr = 5
header_row(ws, hr, ['画面名','イベント','№','処理詳細','チェック仕様','遷移先','備考'])
# (画面名, イベント, [(№, 処理詳細, チェック, 遷移先, 備考), ...])
events = [
 ('注文入力 / onban01.html','index 初期表示',[
   ('1','deviceId(localStorage)を取得する。無ければ UUID を生成し保管する','','',''),
   ('2','設定(口座情報・GAS URL・通知フラグ)を取得する  GET /api/settings','','',''),
   ('3','当日メニュー・在庫を取得する  GET /api/menu/:date','C001','','※SQL①'),
   ('3.1','エラーの場合：トーストを表示し、空一覧とする','','#list',''),
   ('3.2','上記以外：カテゴリタブ・メニューグリッドを描画する','','#list',''),
   ('4','SSE(/api/events)を購読し、10秒自動更新カウントダウンを開始する','','',''),
 ]),
 ('','category カテゴリ切替',[
   ('1','選択カテゴリでメニューグリッドを再描画する','','#list',''),
 ]),
 ('','detail 明細',[
   ('1','選択メニューの詳細(写真/価格/在庫)を表示し、数量を1で初期化する','','#detail',''),
 ]),
 ('','addCart カート追加',[
   ('1','在庫チェックを行う','C006','',''),
   ('2','カートに数量を加算し localStorage に保存、トースト表示','C007','',''),
 ]),
 ('','payment 注文者情報へ',[
   ('1','カート空チェック後、受取方法に応じ配送料・合計を計算し表示する','C005,C009','#payment',''),
 ]),
 ('','order 注文確定（update相当）',[
   ('1','入力チェックを行う','C002-C005','',''),
   ('1.1','エラーの場合：トーストを表示し処理を中断する','','#payment',''),
   ('2','注文を送信する(トランザクション：在庫引当→INSERT)  POST /api/orders','C006,C011','','※SQL②'),
   ('2.1','在庫不足の場合：soldOut を返却し品切れトースト、メニュー再取得','C006','#payment',''),
   ('2.2','エラーの場合：トーストを表示する','','#payment',''),
   ('2.3','上記以外：顧客情報登録(POST /api/customers)、GAS通知、カートをクリアする','','',''),
   ('3','振込案内(口座情報・入金額)を表示する','','#payment(done)',''),
 ]),
 ('','reorder 再注文',[
   ('1','最低注文金額チェックを行う','C008','',''),
   ('2','編集値で新規注文を生成する  POST /api/orders','C006','','※SQL②'),
   ('2.1','在庫不足の場合：処理を中断する','C006','#history',''),
   ('2.2','上記以外：元注文を取消(cancelled)し、GAS通知を送る  PUT /api/orders/:id/status','','#history',''),
 ]),
 ('','history 注文履歴',[
   ('1','deviceId で本人注文を照会する  GET /api/orders?deviceId=','','','※SQL③'),
   ('2','状態別ボタンを構成する(pending:取消/再注文、cancelled:削除、delivered:なし)','','#history',''),
 ]),
]
r = hr + 1
for scr, ev, steps in events:
    first = True
    for (no, detail, chk, to, bk) in steps:
        put(ws, r, 1, scr if first else '', al=top, font=f_bb)
        put(ws, r, 2, ev if first else '', al=top, font=f_bb, fill=fill_ev if first else None)
        indent = '    ' if ('.' in no) else ''
        put(ws, r, 3, no, al=center)
        put(ws, r, 4, indent + detail, al=top)
        put(ws, r, 5, chk, al=center)
        put(ws, r, 6, to, al=center)
        put(ws, r, 7, bk, al=top)
        first = False
        r += 1
widths(ws, {'A':20,'B':22,'C':5,'D':62,'E':12,'F':16,'G':18})
ws.freeze_panes = 'A6'

# ───────────────────── 4. チェック仕様書 ─────────────────────
ws = wb.create_sheet('チェック仕様書')
meta_block(ws, 'チェック仕様書')
hr = 5
header_row(ws, hr, ['チェック番号','チェック内容','エラーCD','エラーメッセージ','SQL/備考'])
checks = [
 ('C001','存在チェック：当日メニュー / daily_menus に当日データが存在しない場合、空表示とする','—','오늘 등록된 메뉴가 없습니다.','SQL①'),
 ('C002','入力必須：氏名 / 値がセットされていない場合、エラー','—','성함과 연락처를 입력해주세요','order'),
 ('C003','入力必須：電話番号 / 値がセットされていない場合、エラー','—','성함과 연락처를 입력해주세요','order'),
 ('C004','入力必須：配送先住所 / 受取方法≠매장픽업 かつ 未入力の場合、エラー','—','주소를 입력해주세요','order'),
 ('C005','最低注文金額 / 受取方法≠매장픽업 かつ 商品合計<20(千W)の場合、注文不可','—','2만원 이상부터 배송 가능합니다','§3.1 2万ウォン未満制約'),
 ('C006','在庫チェック：品切れ / 注文数量>在庫の場合、エラー({success:false, soldOut:[...]})','—','품절된 메뉴: %name%','SQL② tx'),
 ('C007','数量チェック / 数量<1の場合、1に補正(下限ガード)','—','최소 1개 이상이어야 합니다','—'),
 ('C008','再注文 最低金額 / 受取方法≠매장픽업 かつ 商品合計<20(千W)の場合、再注文不可','—','매장픽업 외에는 2만원 이상만 가능합니다','reorder'),
 ('C009','配送料計算 / 受取方法≠매장픽업 かつ 商品合計≥20(千W) → 配送料 +1(千W)','—','(計算規則)','§3.1 配送料ルール'),
 ('C010','管理者認証 / PW不一致の場合、エラー(HTTP 401)  POST /api/admin/auth','—','비밀번호가 올바르지 않습니다.','管理者画面ゲート'),
 ('C011','排他/オーバーセル防止 / 在庫引当は FOR UPDATE 行ロック、不足時はトランザクションをロールバック','—','(同上 C006)','§8 同時実行'),
]
r = hr + 1
for (no, content, cd, msg, sql) in checks:
    put(ws, r, 1, no, al=center, font=f_bb)
    put(ws, r, 2, content, al=top)
    put(ws, r, 3, cd, al=center)
    put(ws, r, 4, msg, al=top)
    put(ws, r, 5, sql, al=top)
    r += 1
r += 1
put(ws, r, 1, 'SQL①', al=top, font=f_bb); put(ws, r, 2, 'GET /api/menu/:date — SELECT * FROM daily_menus WHERE date=? ORDER BY cat,name', al=top); r+=1
put(ws, r, 1, 'SQL②', al=top, font=f_bb); put(ws, r, 2, 'POST /api/orders — SELECT … FOR UPDATE → UPDATE daily_menus SET stock=stock-? → INSERT orders (トランザクション)', al=top); r+=1
put(ws, r, 1, 'SQL③', al=top, font=f_bb); put(ws, r, 2, 'GET /api/orders?deviceId= — SELECT * FROM orders WHERE device_id=? ORDER BY created_at DESC', al=top); r+=1
widths(ws, {'A':12,'B':66,'C':9,'D':34,'E':24})
ws.freeze_panes = 'A6'

# ───────── 画面項目定義書 공통 ─────────
ITEM_HDR = ['№','区分','画面項目名','コントロール区分','項目属性','文字属性','桁数(byte)','NAME','submit処理(呼出)','イベント','初期値','項目説明']

def item_sheet(name, screen_id, screen_name, items, colw):
    ws = wb.create_sheet(name)
    meta_block(ws, '画面項目定義書')
    ws['E2'] = '画面ID'; ws['F2'] = screen_id; ws['G2'] = '画面名'; ws['H2'] = screen_name
    ws['E2'].font = f_lbl; ws['G2'].font = f_lbl; ws['F2'].font = f_b; ws['H2'].font = f_b
    hr = 5
    header_row(ws, hr, ITEM_HDR)
    r = hr + 1
    for it in items:
        for j, v in enumerate(it, 1):
            al = center if j in (1,4,5,6,7) else top
            put(ws, r, j, v, al=al)
        r += 1
    widths(ws, colw)
    ws.freeze_panes = 'A6'
    return ws

# 5. 一覧(メニュー一覧画面)
items_list = [
 [1,'メッセージ','トースト','テキスト','表示','','','toast','','','','エラー/完了時にメッセージ表示'],
 [2,'上部バー','ロゴ・スローガン','ラベル','表示','','','','','','온반','固定表示'],
 [3,'タブ','メニュー','ボタン','表示','','','','onban01.js','go(list)','active','一覧へ'],
 [4,'タブ','장바구니','ボタン','表示','','','cartBadge','onban01.js','go(cart)','0','件数バッジ表示'],
 [5,'タブ','주문내역','ボタン','表示','','','','onban01.js','go(history)','','履歴へ'],
 [6,'日付','本日メニュー日付','ラベル','表示','','','todayLabel','','','当日(KST)','MM/DD表示'],
 [7,'日付','自動更新カウントダウン','ラベル','表示','','半角','2','cd','','10','0で loadMenu 実行'],
 [8,'カテゴリ','カテゴリタブ','ボタン(複数)','表示','','','catTabs','onban01.js','setCat','全체','メニューcatから動的生成'],
 [9,'メニュー','メニュー写真','画像','表示','','','','','openDetail','img_url','無ければ🍲'],
 [10,'メニュー','メニュー名','ラベル','表示','','','','','openDetail','name','子供向けは아이반찬タグ'],
 [11,'メニュー','価格','ラベル','表示','','半角','','','','price×1000','円表示(千W単位)'],
 [12,'メニュー','在庫/品切れ','ラベル','表示','','','','','','stock','在庫0は품절・赤'],
 [13,'メニュー','＋ 담기','ボタン','表示','','','','onban01.js','quickAdd','','品切れ時 disabled / C006'],
 [14,'カート','フローティングカート','ボタン','表示','','','floatCart','onban01.js','go(cart)','非表示','件数/合計表示、件数0で非表示'],
]
item_sheet('画面項目定義書_一覧','onban01.html#list','メニュー一覧画面', items_list,
           {'A':4,'B':10,'C':20,'D':12,'E':8,'F':8,'G':9,'H':12,'I':14,'J':12,'K':14,'L':30})

# 6. 明細(カート/注文者情報/振込案内)
items_det = [
 [1,'メッセージ','トースト','テキスト','表示','','','toast','','','','エラー/完了時にメッセージ表示'],
 [2,'カート','明細行 数量','ステッパー','入力','','半角','','onban01.js','cartQty','qty','±で在庫上限まで'],
 [3,'カート','明細行 削除','ボタン','入力','','','','onban01.js','cartDel','','行削除'],
 [4,'カート','小計','ラベル','表示','','半角','','','','price×qty','円表示'],
 [5,'カート','商品合計','ラベル','表示','','半角','','','','Σ小計','円表示'],
 [6,'注文者','성함','テキスト','入力(必須)','全角','','','oName','','','','C002'],
 [7,'注文者','연락처','テキスト','入力(必須)','半角','','','oPhone','','','','C003'],
 [8,'注文者','受取方法','セレクト','入力','','','','oMemo','onban01.js','recalc','매장픽업','매장픽업/현관앞/경비실/택배보관함/현관수령'],
 [9,'注文者','주소','テキスト','入力','全角','','','oAddr','','','','매장픽업時は非表示 / C004'],
 [10,'注文者','추가 요청사항','テキストエリア','入力(任意)','全角','','','oReq','','','',''],
 [11,'合計','商品合計/配送料/総額','ラベル','表示','','半角','','payTotals','onban01.js','recalc','','C005,C009で算出'],
 [12,'ボタン','주문 확정','ボタン','表示','','','','confirmBtn','onban01.js','placeOrder','','C002-C006、最低金額未満で disabled'],
 [13,'振込案内','銀行/예금주/口座番号','ラベル','表示','','','','bankRows','','','settings.banks',''],
 [14,'振込案内','계좌번호 복사','ボタン','表示','','','','','onban01.js','copyAccount','','クリップボードへコピー'],
 [15,'振込案内','入金額','ラベル','表示','','半角','','payAmount','','','total×1000','円表示'],
]
item_sheet('画面項目定義書_明細','onban01.html#cart/#payment','カート/注文者情報/振込案内画面', items_det,
           {'A':4,'B':10,'C':22,'D':12,'E':10,'F':8,'G':9,'H':12,'I':14,'J':12,'K':14,'L':34})

out = r'C:\Users\user\Documents\内部設計_onban0300_注文入力_controller_v1.0.xlsx'
wb.save(out)
print('saved:', out)
