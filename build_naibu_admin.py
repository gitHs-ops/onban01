# -*- coding: utf-8 -*-
"""온반 管理者(注文・メニュー管理) 컨트롤러 内部設計書 — 참조 템플릿(ppos0300) 6시트 형식."""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

FONT = 'ＭＳ Ｐゴシック'
f_title = Font(name=FONT, size=12, bold=True)
f_h  = Font(name=FONT, size=9, bold=True, color='FFFFFF')
f_b  = Font(name=FONT, size=9)
f_bb = Font(name=FONT, size=9, bold=True)
f_lbl= Font(name=FONT, size=9, bold=True, color='1F4E4E')

fill_hdr = PatternFill('solid', fgColor='086266')
fill_sub = PatternFill('solid', fgColor='D6E8E7')
fill_meta= PatternFill('solid', fgColor='F0F5F4')
fill_ev  = PatternFill('solid', fgColor='EAF3F2')
thin = Side(style='thin', color='9BB7B6')
border = Border(left=thin, right=thin, top=thin, bottom=thin)
wrap  = Alignment(wrap_text=True, vertical='top')
wrapc = Alignment(wrap_text=True, vertical='center', horizontal='center')
top   = Alignment(vertical='top', horizontal='left')
center= Alignment(vertical='center', horizontal='center')

CID, CNM = 'onban0301', '注文・メニュー管理'
wb = Workbook()

def meta_block(ws, title):
    ws['A1'] = title; ws['A1'].font = f_title
    ws['A2'] = 'ID'; ws['B2'] = CID; ws['C2'] = CNM
    ws['A3'] = '業務分割（サブシステム名）'; ws['C3'] = 'オンバン注文システム'
    ws['E3'] = '作成日'; ws['F3'] = '2026-06-26'; ws['G3'] = '作成者'; ws['H3'] = 'キム・ヒョンス'
    for c in ['A2','A3','E3','G3']: ws[c].font = f_lbl
    for c in ['B2','C2','C3','F3','H3']: ws[c].font = f_b
    for r in (2,3):
        for col in range(1,9): ws.cell(row=r, column=col).fill = fill_meta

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
    for col, w in m.items(): ws.column_dimensions[col].width = w

# ───────────────────── 1. 改版履歴 ─────────────────────
ws = wb.active; ws.title = '改版履歴'
meta_block(ws, '改版履歴')
header_row(ws, 5, ['№','変更日','版','変更内容／改版理由','作成','査閲','承認','備考'])
put(ws,6,1,1,al=center); put(ws,6,2,'2026-06-26',al=center); put(ws,6,3,'1.0',al=center)
put(ws,6,4,'新規作成（実稼働コード基準。管理者：メニュー・在庫登録／注文処理／設定コントローラの内部設計）',al=top)
put(ws,6,5,'キム・ヒョンス',al=center); put(ws,6,6,'',al=center); put(ws,6,7,'',al=center); put(ws,6,8,'',al=center)
widths(ws, {'A':5,'B':13,'C':6,'D':70,'E':10,'F':8,'G':8,'H':14}); ws.freeze_panes='A6'

# ───────────────────── 2. 処理概要 ─────────────────────
ws = wb.create_sheet('処理概要')
meta_block(ws, '処理概要')
ws['A5']='機能概要'; ws['A5'].font=f_lbl; ws['A5'].fill=fill_sub
gaiyo=[
 '・管理者画面。タブは メニュー登録 / 注文管理 / 設定 の3種。ポータルからPW認証(sessionStorage)を経て遷移する。',
 '・初期表示：sessionStorage の認証フラグを検証し、未認証なら index.html へリダイレクトする。設定・当日メニュー・当日注文を取得する。',
 '・メニュー登録：日付別にメニュー名/価格/在庫/カテゴリ/写真を入力し保存(トランザクションで daily_menus 全削除→再INSERT、menus へ upsert)。カカオ発送文を自動生成。',
 '・注文管理：当日注文をフィルタ(全体/受付/配送確定/完了/取消)表示。状態遷移(配送確定→配送完了/取消)、返信保存、追加リクエスト確認。未確認件数をタブにバッジ表示。',
 '・通知：状態変更・返信時に顧客端末(管理者端末)→GAS→Solapi でアルリムトーク/SMSを送信する。',
 '・リアルタイム：SSE(/api/events) 購読 → 500ms デバウンスで注文一覧・バッジを自動更新する。',
 '・現行PGM：server/server.js (Express REST + SSE), menu-manager.html (管理者画面)',
]
r=6
for line in gaiyo:
    put(ws,r,1,line,al=top); ws.merge_cells(start_row=r,start_column=1,end_row=r,end_column=8); r+=1
r+=1
ws.cell(row=r,column=1,value='画面遷移').font=f_lbl; ws.cell(row=r,column=1).fill=fill_sub
ws.merge_cells(start_row=r,start_column=1,end_row=r,end_column=8); r+=1
put(ws,r,1,'[ポータル]──管理者/注文管理(PW認証)──▶[管理者] ┬─ タブ:メニュー登録(#menu)\n'
           '                                                  ├─ タブ:注文管理(#orders, バッジ=未確認追加リクエスト件数)\n'
           '                                                  └─ タブ:設定(#settings)',al=top)
ws.merge_cells(start_row=r,start_column=1,end_row=r,end_column=8); ws.row_dimensions[r].height=48; r+=2
ws.cell(row=r,column=1,value='入出力概要').font=f_lbl; ws.cell(row=r,column=1).fill=fill_sub
ws.merge_cells(start_row=r,start_column=1,end_row=r,end_column=8); r+=1
header_row(ws,r,['№','ファイル名','ファイルID','種別','C','R','U','D / 備考']); r+=1
io=[
 [1,'日別メニュー(daily_menus)','daily_menus','DB','○','○','○','保存時に当日分を全削除→再INSERT'],
 [2,'マスターメニュー(menus)','menus','DB','○','○','○','保存時に upsert(count++)'],
 [3,'注文(orders)','orders','DB','','○','○','状態/返信/確認の更新、取消、削除'],
 [4,'設定(settings)','settings','DB','','○','○','口座・通知フラグ・管理者番号・GAS URL'],
 [5,'Solapi(アルリムトーク/SMS)','—','外部','','','','状態変更・返信通知 (GAS経由)'],
]
for row in io:
    for j,v in enumerate(row,1): put(ws,r,j,v,al=center if j in(1,4,5,6,7) else top)
    r+=1
widths(ws,{'A':5,'B':26,'C':14,'D':6,'E':4,'F':4,'G':4,'H':40})

# ───────────────────── 3. イベント詳細 ─────────────────────
ws = wb.create_sheet('イベント詳細')
meta_block(ws, 'イベント詳細')
header_row(ws,5,['画面名','イベント','№','処理詳細','チェック仕様','遷移先','備考'])
events=[
 ('管理者 / menu-manager.html','init 初期表示',[
   ('1','sessionStorage の認証フラグ(onban_admin)を検証する','C001','',''),
   ('1.1','未認証の場合：index.html へリダイレクトする','C001','index.html',''),
   ('2','設定を取得する  GET /api/settings','','',''),
   ('3','当日メニューを取得しテーブルに展開する  GET /api/menu/:date','','#menu','※SQL①'),
   ('4','当日注文を取得しバッジを更新する  GET /api/orders?date=','','#orders','※SQL②'),
   ('5','SSE(/api/events)を購読する(注文管理タブ表示時に自動再読込)','','',''),
 ]),
 ('','tab タブ切替',[
   ('1','選択タブを表示し、注文管理選択時は loadOrders を実行する','','#menu/#orders/#settings',''),
 ]),
 ('[メニュー登録]','loadDaily 日付別メニュー取得',[
   ('1','選択日付のメニューを取得しテーブル行に展開する  GET /api/menu/:date','','','※SQL①'),
   ('2','カカオ発送文を生成する','','',''),
 ]),
 ('','loadFromMaster 辞書から取込',[
   ('1','マスターメニューを取得し行に追加する(在庫0)  GET /api/menu/all','','',''),
 ]),
 ('','saveDaily 保存（update相当）',[
   ('1','日付未選択チェックを行う','C002','',''),
   ('2','行から名称のあるメニューのみ収集する','C003','',''),
   ('3','保存する(トランザクション：daily_menus 当日分 DELETE→INSERT、menus upsert)  POST /api/menu/daily','','','※SQL③'),
   ('3.1','エラーの場合：トーストを表示する','','#menu',''),
   ('3.2','上記以外：完了トースト、カカオ発送文を再生成する','','#menu',''),
 ]),
 ('[注文管理]','loadOrders 注文取得',[
   ('1','選択日付の注文を取得する  GET /api/orders?date=','','','※SQL②'),
   ('2','フィルタ(全体/受付/配送確定/完了/取消)で描画する','','#orders',''),
   ('3','未確認の追加リクエスト件数をバッジに表示する','C007','',''),
 ]),
 ('','setStatus 状態遷移',[
   ('1','状態を更新する(取消時は在庫を復元)  PUT /api/orders/:id/status','C004,C005','','※SQL④'),
   ('2','状態別アルリムトーク/SMSを送信する(GAS経由)','C008','#orders',''),
 ]),
 ('','ackReq 追加リクエスト確認',[
   ('1','addreq_acked=1 を更新しバッジを解除する  PUT /api/orders/:id/addreq-ack','','#orders',''),
 ]),
 ('','saveReply 返信保存',[
   ('1','返信を保存し addreq_acked=1 を同時更新する  PUT /api/orders/:id/reply','C006','','※SQL⑤'),
   ('2','管理者返信アルリムトーク/SMSを送信する(GAS経由)','C008','#orders',''),
 ]),
 ('','delOrder 削除',[
   ('1','取消済注文を削除する  DELETE /api/orders/:id','','#orders',''),
 ]),
 ('[設定]','saveSettings 設定保存',[
   ('1','口座/通知フラグ/管理者番号/GAS URL を保存する  POST /api/settings','','#settings','※SQL⑥'),
 ]),
]
r=6
for scr,ev,steps in events:
    first=True
    for (no,detail,chk,to,bk) in steps:
        put(ws,r,1,scr if first else '',al=top,font=f_bb)
        put(ws,r,2,ev if first else '',al=top,font=f_bb,fill=fill_ev if first else None)
        put(ws,r,3,no,al=center)
        put(ws,r,4,('    ' if '.' in no else '')+detail,al=top)
        put(ws,r,5,chk,al=center); put(ws,r,6,to,al=center); put(ws,r,7,bk,al=top)
        first=False; r+=1
widths(ws,{'A':22,'B':24,'C':5,'D':60,'E':12,'F':22,'G':16}); ws.freeze_panes='A6'

# ───────────────────── 4. チェック仕様書 ─────────────────────
ws = wb.create_sheet('チェック仕様書')
meta_block(ws, 'チェック仕様書')
header_row(ws,5,['チェック番号','チェック内容','エラーCD','エラーメッセージ','SQL/備考'])
checks=[
 ('C001','管理者認証 / sessionStorage.onban_admin≠"1" の場合、index.html へリダイレクト。PW検証は POST /api/admin/auth(不一致401)','—','비밀번호가 올바르지 않습니다.','ポータルゲート'),
 ('C002','日付未選択 / メニュー保存時に日付が未選択の場合、エラー','—','날짜를 선택하세요','saveDaily'),
 ('C003','メニュー名必須 / 名称が空の行は保存対象から除外する','—','(行スキップ)','saveDaily'),
 ('C004','状態遷移規則 / pending→confirmed→delivered、または →cancelled のみ許可','—','(ボタン制御)','§3.3 状態遷移'),
 ('C005','取消時 在庫復元 / status=cancelled かつ 元状態≠cancelled の場合、items の数量を daily_menus.stock に加算(トランザクション)','—','—','SQL④'),
 ('C006','返信時 バッジ解除 / 返信保存時に addreq_acked=1 を同時更新する','—','—','saveReply'),
 ('C007','追加リクエスト バッジ / status≠cancelled かつ addreq_acked=0 かつ additional_request 非空 の件数を表示','—','(件数表示)','updateBadge'),
 ('C008','通知送信 / 状態別(受付/配送確定/配送完了/取消)・返信テンプレートを GAS→Solapi で送信。GAS URL 未設定時はスキップ','—','—','§3.5 アルリムトーク4種'),
]
r=6
for (no,content,cd,msg,sql) in checks:
    put(ws,r,1,no,al=center,font=f_bb); put(ws,r,2,content,al=top)
    put(ws,r,3,cd,al=center); put(ws,r,4,msg,al=top); put(ws,r,5,sql,al=top); r+=1
r+=1
sqls=[
 ('SQL①','GET /api/menu/:date — SELECT * FROM daily_menus WHERE date=? ORDER BY cat,name'),
 ('SQL②','GET /api/orders?date= — SELECT * FROM orders WHERE date=? ORDER BY created_at DESC'),
 ('SQL③','POST /api/menu/daily — DELETE daily_menus WHERE date=? → INSERT daily_menus → INSERT … ON DUPLICATE KEY UPDATE menus (トランザクション)'),
 ('SQL④','PUT /api/orders/:id/status — (cancelled時) UPDATE daily_menus SET stock=stock+? → UPDATE orders SET status=? (トランザクション)'),
 ('SQL⑤','PUT /api/orders/:id/reply — UPDATE orders SET admin_reply=?, reply_at=?, addreq_acked=1 WHERE id=?'),
 ('SQL⑥','POST /api/settings — INSERT … ON DUPLICATE KEY UPDATE settings(k,v)'),
]
for code,desc in sqls:
    put(ws,r,1,code,al=top,font=f_bb); put(ws,r,2,desc,al=top); r+=1
widths(ws,{'A':12,'B':66,'C':9,'D':34,'E':24}); ws.freeze_panes='A6'

# ───────── 画面項目定義書 ─────────
ITEM_HDR=['№','区分','画面項目名','コントロール区分','項目属性','文字属性','桁数(byte)','NAME','submit処理(呼出)','イベント','初期値','項目説明']
def item_sheet(name, sid, sname, items, colw):
    ws=wb.create_sheet(name); meta_block(ws,'画面項目定義書')
    ws['E2']='画面ID'; ws['F2']=sid; ws['G2']='画面名'; ws['H2']=sname
    ws['E2'].font=f_lbl; ws['G2'].font=f_lbl; ws['F2'].font=f_b; ws['H2'].font=f_b
    header_row(ws,5,ITEM_HDR); r=6
    for it in items:
        for j,v in enumerate(it,1):
            put(ws,r,j,v,al=center if j in(1,4,5,6,7) else top)
        r+=1
    widths(ws,colw); ws.freeze_panes='A6'

# 5. 一覧 = 注文管理タブ
items_orders=[
 [1,'タブ','メニュー登録','ボタン','表示','','','','menu-manager.js','tab(menu)','active',''],
 [2,'タブ','注文管理','ボタン','表示','','','ordBadge','menu-manager.js','tab(orders)','','未確認追加リクエスト件数バッジ / C007'],
 [3,'タブ','設定','ボタン','表示','','','','menu-manager.js','tab(settings)','',''],
 [4,'絞込','注文日','日付','入力','','','orderDate','menu-manager.js','loadOrders','当日',''],
 [5,'フィルタ','全体/受付/配送確定/完了/取消','ボタン群','入力','','','filters','menu-manager.js','setFilter','全体',''],
 [6,'注文カード','成名・連絡先','ラベル','表示','','','','','','name/phone',''],
 [7,'注文カード','日時/受取/住所','ラベル','表示','','','','','','time/memo/addr','再注文は🔁表示'],
 [8,'注文カード','状態バッジ','ラベル','表示','','','','','','status','pending/confirmed/delivered/cancelled'],
 [9,'注文カード','明細・合計','ラベル','表示','','半角','','','','items/total','合計は円表示'],
 [10,'注文カード','新規リクエスト','ラベル+ボタン','表示','','','','','ackReq','','未確認時●新規 / C007'],
 [11,'注文カード','返信入力','テキスト','入力','全角','','','rep-{id}','menu-manager.js','saveReply','admin_reply','C006/C008'],
 [12,'注文カード','配送確定','ボタン','表示','','','','menu-manager.js','setStatus(confirmed)','','pending時のみ / C004'],
 [13,'注文カード','配送完了','ボタン','表示','','','','menu-manager.js','setStatus(delivered)','','confirmed時のみ / C004'],
 [14,'注文カード','注文取消','ボタン','表示','','','','menu-manager.js','setStatus(cancelled)','','C005 在庫復元'],
 [15,'注文カード','削除','ボタン','表示','','','','menu-manager.js','delOrder','','cancelled時のみ'],
]
item_sheet('画面項目定義書_一覧','menu-manager.html#orders','注文管理画面', items_orders,
           {'A':4,'B':10,'C':24,'D':12,'E':8,'F':8,'G':9,'H':12,'I':16,'J':18,'K':12,'L':34})

# 6. 明細 = メニュー登録タブ + 設定
items_menu=[
 [1,'メニュー登録','日付','日付','入力(必須)','','','menuDate','menu-manager.js','loadDaily','当日','C002'],
 [2,'メニュー登録','＋ 行追加','ボタン','表示','','','','menu-manager.js','addMenuRow','',''],
 [3,'メニュー登録','辞書から取込','ボタン','表示','','','','menu-manager.js','loadFromMaster','','GET /api/menu/all'],
 [4,'メニュー登録','保存','ボタン','表示','','','','menu-manager.js','saveDaily','','POST /api/menu/daily / 트랜잭션'],
 [5,'テーブル','メニュー名','テキスト','入力','全角','','m-name','','','','C003 必須'],
 [6,'テーブル','カテゴリ','セレクト','入力','','','m-cat','','','メイン','메인/국/반찬/김치/아이반찬/기타'],
 [7,'テーブル','価格(千W)','テキスト','入力','半角','6(1)','m-price','','','0','DECIMAL(6,1)'],
 [8,'テーブル','在庫','テキスト','入力','半角','','m-stock','','','0','INT'],
 [9,'テーブル','アイ(子供向け)','チェック','入力','','','m-child','','','OFF','child TINYINT'],
 [10,'テーブル','写真URL','テキスト','入力','半角','','m-img','','','','img_url'],
 [11,'テーブル','行削除','ボタン','表示','','','','','delRow','',''],
 [12,'メニュー登録','カカオ発送文','テキスト','表示','','','kakaoText','','copyKakao','','保存内容から自動生成'],
 [13,'設定','銀行/예금주/계좌번호','テキスト','入力','','','setBank/setHolder/setAccount','','','settings.banks',''],
 [14,'設定','アルリムトーク使用','チェック','入力','','','setAlim','','','ON','alimtalkEnabled'],
 [15,'設定','SMSフォールバック','チェック','入力','','','setSms','','','ON','smsEnabled'],
 [16,'設定','管理者通知番号','テキスト','入力','半角','','setAdminPhone','','','adminPhone',''],
 [17,'設定','GAS通知URL','テキスト','入力','半角','','setGasSms','','','gasSmsUrl',''],
 [18,'設定','設定保存','ボタン','表示','','','','menu-manager.js','saveSettings','','POST /api/settings'],
]
item_sheet('画面項目定義書_明細','menu-manager.html#menu/#settings','メニュー登録／設定画面', items_menu,
           {'A':4,'B':12,'C':22,'D':12,'E':8,'F':8,'G':9,'H':18,'I':16,'J':12,'K':14,'L':30})

import os
out = r'C:\Users\user\Documents\内部設計_onban0301_管理者_controller_v1.0.xlsx'
wb.save(out)
with open('_admin_out.txt','w',encoding='utf-8') as f: f.write('saved '+out)
