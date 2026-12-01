import os
import random
import sys
import time
import pygame as pg


WIDTH, HEIGHT = 1100, 650
DELTA = {
    pg.K_UP: (0, -5),
    pg.K_DOWN: (0, 5),
    pg.K_LEFT: (-5, 0),
    pg.K_RIGHT: (5, 0)
}
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(rct: pg.Rect) -> tuple[bool, bool]:
    """
    引数：こうかとんRect or 爆弾Rect（Surfaceじゃないよ）\n
    戻り値：タプル（横方向判定結果, 縦方向判定結果）\n
    画面内ならTrue 画面外ならFalse
    """
    yoko, tate = True, True
    if rct.left < 0 or WIDTH < rct.right:  # 横方向のはみ出し判定
        yoko = False
    if rct.top < 0 or HEIGHT < rct.bottom:  # 縦方向のはみ出し判定
        tate = False
    return yoko, tate


def gameover(screen: pg.Surface) -> None:
    """
    引数：画面のSurface（screenなど）\n
    戻り値：なし\n
    ５秒間ゲームオーバーを表示
    """
    # 黒い矩形を描画するための空のSurfaceを作り，黒い矩形を描画する
    go_img = pg.Surface((WIDTH, HEIGHT))
    pg.draw.rect(go_img , (0, 0, 0), (0, 0, WIDTH, HEIGHT), 0)

    # 1のSurfaceの透明度を設定する
    go_img.set_alpha(200)

    # 白文字でGame Overと書かれたフォントSurfaceを作り，1のSurfaceにblitする
    fonto = pg.font.Font(None, 80)
    txt = fonto.render("GameOver", True, (255, 255, 255))
    txt_rect = txt.get_rect()
    txt_rect.center = (WIDTH/2,HEIGHT/2)
    go_img.blit(txt,txt_rect)

    # こうかとん画像をロードし，こうかとんSurfaceを作り，1のSurfaceにblitする
    kkn_img = pg.image.load("fig/8.png")
    kkn_rct = kkn_img.get_rect()
    # こうかとんの位置，左右それぞれのリスト（[0]が左で[1]が右）
    # 左：X=テキスト左端の位置-こうかとんの幅-10 , Y=テキストの縦中央-こうかとんの高さ半分
    # 右：X=テキストの右端の位置+10 , Y=テキストの縦中央-こうかとんの高さ半分
    kkn_w_rct = [
        ((txt_rect.left - kkn_rct.width - 10) , (txt_rect.centery - (kkn_rct.height / 2))),  
        ((txt_rect.right + 10) , (txt_rect.centery - (kkn_rct.height / 2)))  
    ]
    go_img.blit(kkn_img,kkn_w_rct[0])
    go_img.blit(kkn_img,kkn_w_rct[1])  

    screen.blit(go_img, [0, 0]) 
    pg.display.update()
    time.sleep(5)
    

def init_bb_imgs() -> tuple[list[pg.Surface], list[int]]:
    """
    引数：なし\n
    戻り値：タプル（弾のSurfaceのリスト,弾の加速度の整数リスト）\n
    それぞれ11段階で弾の大きさや加速度を変えるためのリストを含むタプルを返す
    """
    bb_imgs = []  # 弾のSurfaceリスト格納用
    bb_accs = [a for a in range(1, 11)]  # 加速度リスト

    # 11通りの弾の大きさのSurfaceリストを作成（Surfaceの定義から色，大きさ指定，背景の透過に至るまで）
    for r in range(1, 11):
        bb_img = pg.Surface((20*r, 20*r))
        pg.draw.circle(bb_img, (255, 0, 0), (10*r, 10*r), 10*r) 
        bb_img.set_colorkey((0, 0, 0))
        bb_imgs.append(bb_img)

    return bb_imgs, bb_accs


def get_kk_imgs() -> dict[tuple[int, int], pg.Surface]:
    """
    引数：なし\n
    戻り値：辞書（キーを移動方向のタプル，バリューを該当の方向を向いたこうかとんの画像Surface）\n
    入力方向に応じたこうかとん画像Surfaceを保存した辞書を返す
    """
    kk_left = pg.image.load("fig/3.png")  # 左を向いたこうかとん
    kk_right = pg.transform.flip(kk_left,True,False)  # 右を向いたこうかとん
    kk_dict = {
        ( 0, 0): pg.transform.rotozoom(kk_left, 0, 0.9), # キー押下がない場合
        (+5, 0): pg.transform.rotozoom(kk_right, 0, 0.9), # 右
        (+5,-5): pg.transform.rotozoom(kk_right, 45, 0.9), # 右上
        (+5,+5): pg.transform.rotozoom(kk_right, -45, 0.9), # 右下
        ( 0,-5): pg.transform.rotozoom(kk_right, 90, 0.9), # 上
        (-5, 0): pg.transform.rotozoom(kk_left, 0, 0.9), # 左
        (-5,-5): pg.transform.rotozoom(kk_left, -45, 0.9), # 左上
        (-5,+5): pg.transform.rotozoom(kk_left, 45, 0.9), # 左下
        ( 0,+5): pg.transform.rotozoom(kk_right, -90, 0.9) # 下
    }

    return kk_dict


def calc_orientation(org: pg.Rect, dst: pg.Rect, 
                     current_xy: tuple[float, float]) -> tuple[float, float]:
    """
    引数：追尾する物体のRect（例：爆弾）,追尾対象のRect（例：こうかとん），現在の爆弾Rectの位置のタプル\n
    戻り値：追尾状況に応じた爆弾Rectの位置のタプル\n
    orgがdstに向かって追尾する\n
    注意：加速処理前の純粋な爆弾Rectの位置のタプルを用いなければならない
    """
    vec = [ dst.centerx - org.centerx , dst.centery - org.centery ]  # 差ベクトルの演算
    norm = (vec[0]**2 + vec[1]**2) ** 0.5  # √は0.5乗（1/2乗）

    if norm < 300:  # ノルムが300未満の場合は，計算前の方向を返す
        return current_xy
    else:
        # ノルムが√50になるように正規化する（ノルムの正規化は√50÷ノルム）
        scale = (50**0.5) / norm
        vx = vec[0] * scale  # 正規化したノルムをかける
        vy = vec[1] * scale  # 正規化したノルムをかける

    return vx, vy


def main():
    pg.display.set_caption("逃げろ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    bg_img = pg.image.load("fig/pg_bg.jpg")    
    kk_img = pg.transform.rotozoom(pg.image.load("fig/3.png"), 0, 0.9)
    kk_rct = kk_img.get_rect()
    kk_rct.center = 300, 200
    bb_img = pg.Surface((20, 20))  # 空のSurfaceの作成
    pg.draw.circle(bb_img, (255, 0, 0), (10, 10), 10)  # 赤い円を描画
    bb_img.set_colorkey((0, 0, 0))  # 黒部分の透過
    bb_rct = bb_img.get_rect()  # 爆弾Rectの取得
    bb_rct.centerx = random.randint(0, WIDTH)  # 爆弾の初期横座標
    bb_rct.centery = random.randint(0, HEIGHT)  # 爆弾の初期縦座標
    vx, vy = +5, +5  # 爆弾の速度
    clock = pg.time.Clock()
    tmr = 0

    bb_imgs, bb_accs = init_bb_imgs()
    kk_imgs = get_kk_imgs()

    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT: 
                return

        if kk_rct.colliderect(bb_rct):  # こうかとんと爆弾がぶつかったら
            # print("ゲームオーバー")
            # return  # ゲームオーバー
            gameover(screen)  # ゲームオーバーを実行

        screen.blit(bg_img, [0, 0]) 

        key_lst = pg.key.get_pressed()
        sum_mv = [0, 0]
        # if key_lst[pg.K_UP]:
        #     sum_mv[1] -= 5
        # if key_lst[pg.K_DOWN]:
        #     sum_mv[1] += 5
        # if key_lst[pg.K_LEFT]:
        #     sum_mv[0] -= 5
        # if key_lst[pg.K_RIGHT]:
        #     sum_mv[0] += 5
        for key, mv in DELTA.items():
            if key_lst[key]:
                sum_mv[0] += mv[0]  # 横移動量
                sum_mv[1] += mv[1]  # 縦移動量

        kk_rct.move_ip(sum_mv)
        kk_img = kk_imgs[tuple(sum_mv)]
        if check_bound(kk_rct) != (True, True):  # 横か縦のどちらかがはみ出ていたら
            kk_rct.move_ip(-sum_mv[0], -sum_mv[1])  # 更新前の位置に戻す
        screen.blit(kk_img, kk_rct)

        vx , vy = calc_orientation(bb_rct,kk_rct,(vx,vy))  # vxとvyをそれぞれ追尾用に演算する

        avx = vx*bb_accs[min(tmr//500, 9)]  # タイマー500ごとに加速
        avy = vy*bb_accs[min(tmr//500, 9)]  # タイマー500ごとに加速

        bb_img = bb_imgs[min(tmr//500, 9)]  # タイマー500ごとに拡大
        bb_rct.width = bb_img.get_rect().width  # 大きさに応じてRectを更新
        bb_rct.height = bb_img.get_rect().height  # 大きさに応じてRectを更新

        bb_rct.move_ip(avx, avy)  # 爆弾の移動
        yoko, tate = check_bound(bb_rct)
        if not yoko:  # 横方向にはみ出ていたら
            vx *= -1  # vxの符号を反転させる
        if not tate:  # 縦方向にはみ出ていたら
            vy *= -1  # vyの符号を反転させる

        screen.blit(bb_img, bb_rct)
        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()
