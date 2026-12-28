# plasmatoy

バイクのマフラーを覆う形の密閉トーラス内でプラズマ発光させるデバイス
- 川崎区や足立区のガラの悪いバイカーに売る
- usb(PD交渉9V)から電源を取る
- シリンダー表面を雷が走っているように見えることが要件

![img](https://github.com/user-attachments/assets/b98fe722-a336-48fa-abb9-a1a11057c506)
![img](https://github.com/user-attachments/assets/fb40cf00-6960-478c-9c27-7100a594e514)

## 購入

### ポンプ ─ ホース ─ バルブ ─ T字（真空計）─ タケノコ変換 ─ ゴム管 ─ ガラス排気口

- 真空ポンプ 4800円:https://jp.mercari.com/shops/product/2JYrS7stMz2pu74uF2nMNp
	- WEIMALL A68N10
	- https://github.com/user-attachments/assets/181646c4-0ee0-4290-84fd-c161c2a93fe4
- ホースとバルブ https://jp.mercari.com/item/m27967269826
- 真空計測器
	- [aliexpress1](https://ja.aliexpress.com/item/1005013250326643.html?spm=a2g0o.productlist.main.11.4e805328NhSQ3F&algo_pvid=27da4710-6f25-42e4-9ed3-2d37917989eb&algo_exp_id=27da4710-6f25-42e4-9ed3-2d37917989eb-10&pdp_ext_f=%7B%22order%22%3A%22121%22%2C%22spu_best_type%22%3A%22price%22%2C%22eval%22%3A%221%22%2C%22fromPage%22%3A%22search%22%7D&pdp_npi=6%40dis%21JPY%2120932%2110051%21%21%21128.99%2161.94%21%40212e37eb17955937683534311e0c93%2112000060667426057%21sea%21JP%210%21ABX%211%210%21n_tag%3A-29910%3Bd%3Acee88a2c%3Bm03_new_user%3A-29895%3BpisId%3A5000000220123542&curPageLogUid=uIim4Uqr85bi&utparam-url=scene%3Asearch%7Cquery_from%3A%7Cx_object_id%3A1005013250326643%7C_p_origin_prod%3A)

## 段取り

部分部分で市販版と自作版を用意

- 減圧透明ガラスG
	- 市販版G0：球型白熱電球
	- 自作版G1：
	- 量産版G2：
- 回路C
	- 市販版C0：CCFLインバーター
	- 自作版C1：555 + MOSFET + フライバックトランス
	- 量産版C2：PCBサービスで作る → [board06](board06/README.md)（前作 [board05](board05/README.md)、[board04](board04/README.md)、[board03](board03/README.md)、[board02](board02/README.md)、[board01](board01/README.md)、[board00](board00/README.md)）
- ソフトウェアS
	- 自作版S0：何V・何Torrで光り始めるか

## 図の生成

```sh
make run   # = uv run main.py → out/figure_*.svg を出力
```

### 回路図

最新は [board06](board06/README.md)。USB-C（PD で最大 20V を交渉、5–15V の場合は約 19.3V へ昇圧）から 20W 級（点灯時 3 系統合計 52W・約 1.6 kVrms、未点灯時は 7 kV 超へ自律ブースト）を 3 系統つくる。共振基板は IC 0 個・高圧コンデンサ 0 個で、主昇圧トランス二次接地側（Pin 4）の小型直列 CT（`CM0403CG`）磁気帰還＋ゲート AC 結合（`C310 = 100 nF`）により MOSFET しきい値個体差（最小〜最大）全幅で自励起動し、1 枚だけでも動く。制御基板のジャンパ線（`J202`）で 3 枚を輪につなぐと、位相が 120° ずつに分かれ電源バス AC リプル電流が −84% 低減する（総部品 95 点・27 種）。

基板（100×100 mm フォーク形状。左が制御 C、右が上から共振 1・2・3 と給電 P。C 境界のミシン目で割り、5 ピンのケーブルまたは直挿しでつなぐ。高圧配線は裏面直線 1 本のみ）

![board06 基板](board06/board_top.png)

給電回路 P（`HUSB238` で最大 20V 要求、`SW101`＋`AO3401A` ×2 並列で主電源入切、`XL6008E1` で 5–15V → 19.34V 昇圧 / 20V 時は自動素通し。18 点）

![board06 給電回路](board06/sch_power.png)

制御回路 C（各系統の `V+` ジャンパ `J210/J220/J230` と、`board02` 互換 120° 3 相リング同期パッチソケット `J202`。マイコンはまだ載せない）

![board06 制御回路](board06/sch_control.png)

共振回路 1・2・3（20V → 点灯時約 1.6 kVrms・3 枚計 52W、未点灯時は高圧自律ブースト。`CM0403CG` 二次 Pin 4 直列 CT 帰還・IC 0 個・高圧コンデンサ 0 個）

![board06 共振回路](board06/sch_resonant.png)

- 回路図の PDF は [board06/schematic.pdf](board06/schematic.pdf)
- 原理、式の導出、4 世代比較、PG 再起動廃止の実証は [technical_report_board06.pdf](https://github.com/lzpel/plasmatoy/releases/download/text-20261206/technical_report_board06.pdf)（[リリース text-20261206](https://github.com/lzpel/plasmatoy/releases/tag/text-20261206)）
- 実機は未製作。動作は ngspice のシミュレーションで確かめた範囲（詳細と未確認事項は [board06/README.md](board06/README.md)）
- 前作 [board05](board05/README.md) は高圧コンデンサ 3 直列帰還（IC 0 個）、[board04](board04/README.md) は `LM393` + `IR2104` 自励、[board03](board03/README.md) は `IR2153S` 他励、[board02](board02/README.md) は 9V 1 石 Royer 自励、[board01](board01/README.md) は比較器と H ブリッジ駆動

### パッシェン曲線（ソフトウェアS0: 何V・何Torrで光り始めるか）

![パッシェン曲線](https://lzpel.github.io/plasmatoy/figure_paschen.svg)

- V_b = B·pd / (ln(A·pd) − ln(ln(1 + 1/γ)))。A, B は Raizer "Gas Discharge Physics" の概算値、γ = 0.01
- 直流・平行平板の理論値。数十kHz の交流（誘電体バリア放電）で動かす実機では、これより低い電圧で光る見込み
