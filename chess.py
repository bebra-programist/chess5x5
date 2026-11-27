import pygame
import random
import sys

BOARD_SIZE, SIDEBAR_W = 550, 280
WIDTH, HEIGHT = BOARD_SIZE + SIDEBAR_W, BOARD_SIZE
ROWS, COLS = 5, 5
SQ_SIZE = BOARD_SIZE // COLS

BG_DARK, PANEL_DARK = (38, 37, 34), (30, 29, 27)
CARD_BG, CARD_HOVER = (48, 46, 43), (58, 56, 52)
SQ_LIGHT, SQ_DARK = (235, 236, 208), (115, 149, 82)
SQ_LAST, SQ_SEL, SQ_CHECK = (245, 246, 130), (186, 202, 68), (235, 97, 80)
BTN_GREEN, BTN_HOVER, BTN_GRAY = (129, 182, 76), (149, 204, 94), (60, 58, 54)
TEXT_W, TEXT_M = (255, 255, 255), (168, 167, 162)

VALS = {'P': 100, 'N': 300, 'B': 320, 'R': 500, 'Q': 900, 'K': 20000}
UNICODE_PIECES = {
    'wK': '♔', 'wQ': '♕', 'wR': '♖', 'wB': '♗', 'wN': '♘', 'wP': '♙',
    'bK': '♚', 'bQ': '♛', 'bR': '♜', 'bB': '♝', 'bN': '♞', 'bP': '♟'
}

START_BOARD = [
    ['bR', 'bN', 'bB', 'bQ', 'bK'],
    ['bP', 'bP', 'bP', 'bP', 'bP'],
    ['--', '--', '--', '--', '--'],
    ['wP', 'wP', 'wP', 'wP', 'wP'],
    ['wR', 'wN', 'wB', 'wQ', 'wK']
]

BOTS = [
    {'id': 1, 'name': 'Мартин', 'title': 'Новичок', 'elo': '400', 'badge': (118, 150, 86), 'desc': 'Играет расслабленно и часто зевает фигуры'},
    {'id': 2, 'name': 'Нельсон', 'title': 'Любитель', 'elo': '1000', 'badge': (214, 158, 46), 'desc': 'Видит простые вилки и любит атаковать'},
    {'id': 3, 'name': 'Магнус', 'title': 'Мастер', 'elo': '1800', 'badge': (217, 83, 79), 'desc': 'Просчитывает комбинации на 4 хода вперёд'}
]

TIME_MODES = [
    {'label': 'Без таймера', 'sec': None},
    {'label': '1 мин', 'sec': 60.0},
    {'label': '3 мин', 'sec': 180.0}
]


class Chess5x5:
    def __init__(self, time_sec=None, player_col='w'):
        self.board = [row[:] for row in START_BOARD]
        self.turn = 'w'
        self.player_col = player_col
        self.bot_col = 'b' if player_col == 'w' else 'w'
        self.game_over = False
        self.res_title, self.res_sub = '', ''
        self.last_move, self.check_pos = None, None
        self.timed = time_sec is not None
        self.w_time = time_sec if self.timed else 0.0
        self.b_time = time_sec if self.timed else 0.0

    def in_b(self, r, c):
        return 0 <= r < ROWS and 0 <= c < COLS

    def get_pseudo(self, b, col):
        moves = list()
        en = 'b' if col == 'w' else 'w'
        step = -1 if col == 'w' else 1
        for r in range(ROWS):
            for c in range(COLS):
                p = b[r][c]
                if p == '--' or p[0] != col:
                    continue
                t = p[1]
                if t == 'P':
                    if self.in_b(r + step, c) and b[r + step][c] == '--':
                        moves.append(((r, c), (r + step, c)))
                    for dc in (-1, 1):
                        if self.in_b(r + step, c + dc) and b[r + step][c + dc].startswith(en):
                            moves.append(((r, c), (r + step, c + dc)))
                elif t in ('R', 'B', 'Q'):
                    dirs = list()
                    if t in ('R', 'Q'):
                        dirs.extend([(1, 0), (-1, 0), (0, 1), (0, -1)])
                    if t in ('B', 'Q'):
                        dirs.extend([(1, 1), (1, -1), (-1, 1), (-1, -1)])
                    for dr, dc in dirs:
                        nr, nc = r + dr, c + dc
                        while self.in_b(nr, nc):
                            if b[nr][nc] == '--':
                                moves.append(((r, c), (nr, nc)))
                            elif b[nr][nc].startswith(en):
                                moves.append(((r, c), (nr, nc)))
                                break
                            else:
                                break
                            nr, nc = nr + dr, nc + dc
                else:
                    deltas = [(-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)] if t == 'N' else [
                        (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]
                    for dr, dc in deltas:
                        nr, nc = r + dr, c + dc
                        if self.in_b(nr, nc) and not b[nr][nc].startswith(col):
                            moves.append(((r, c), (nr, nc)))
        return moves

    def temp_move(self, b, m):
        nb = [row[:] for row in b]
        (r1, c1), (r2, c2) = m
        p = nb[r1][c1]
        nb[r1][c1] = '--'
        if p == 'wP' and r2 == 0:
            p = 'wQ'
        elif p == 'bP' and r2 == ROWS - 1:
            p = 'bQ'
        nb[r2][c2] = p
        return nb

    def find_king(self, b, col):
        for r in range(ROWS):
            for c in range(COLS):
                if b[r][c] == col + 'K':
                    return (r, c)
        return None

    def in_check(self, b, col):
        kp = self.find_king(b, col)
        if not kp:
            return True
        en = 'b' if col == 'w' else 'w'
        return any(end == kp for _, end in self.get_pseudo(b, en))

    def get_legal(self, b, col):
        return [m for m in self.get_pseudo(b, col) if not self.in_check(self.temp_move(b, m), col)]

    def insufficient(self):
        ps = [self.board[r][c][1] for r in range(ROWS) for c in range(COLS) if self.board[r][c] != '--']
        return len(ps) == 2 or (len(ps) == 3 and ('N' in ps or 'B' in ps))

    def apply(self, m):
        self.board = self.temp_move(self.board, m)
        self.last_move = m
        self.turn = 'b' if self.turn == 'w' else 'w'
        chk = self.in_check(self.board, self.turn)
        self.check_pos = self.find_king(self.board, self.turn) if chk else None
        legal = self.get_legal(self.board, self.turn)
        if not legal:
            self.game_over = True
            if chk:
                self.res_title, self.res_sub = 'МАТ', ('Белые победили!' if self.turn == 'b' else 'Чёрные победили!')
            else:
                self.res_title, self.res_sub = 'ПАТ', 'Ничья — нет ходов'
        elif self.insufficient():
            self.game_over = True
            self.res_title, self.res_sub = 'НИЧЬЯ', 'Недостаточно фигур'

    def tick_time(self, dt):
        if not self.timed or self.game_over:
            return
        if self.turn == 'w':
            self.w_time = max(0.0, self.w_time - dt)
            if self.w_time == 0.0:
                self.game_over = True
                self.res_title, self.res_sub = 'ВРЕМЯ ВЫШЛО', 'Чёрные победили!'
        else:
            self.b_time = max(0.0, self.b_time - dt)
            if self.b_time == 0.0:
                self.game_over = True
                self.res_title, self.res_sub = 'ВРЕМЯ ВЫШЛО', 'Белые победили!'


def fmt_time(sec):
    s = int(sec + 0.99)
    return f'{s // 60:02d}:{s % 60:02d}'


def eval_board(b, bot_col):
    sc = 0
    for r in range(ROWS):
        for c in range(COLS):
            p = b[r][c]
            if p != '--':
                v = VALS[p[1]] + ((2 - abs(2 - r)) + (2 - abs(2 - c))) * 6
                sc += v if p[0] == bot_col else -v
    return sc


def minimax(game, b, depth, alpha, beta, max_p):
    col = game.bot_col if max_p else game.player_col
    moves = game.get_legal(b, col)
    if depth == 0 or not moves:
        if not moves:
            return ((-99999 if max_p else 99999) if game.in_check(b, col) else 0), None
        return eval_board(b, game.bot_col), None
    moves.sort(key=lambda m: b[m[1][0]][m[1][1]] != '--', reverse=True)
    best = random.choice(moves)
    if max_p:
        max_ev = -float('inf')
        for m in moves:
            ev, _ = minimax(game, game.temp_move(b, m), depth - 1, alpha, beta, False)
            if ev > max_ev:
                max_ev, best = ev, m
            alpha = max(alpha, ev)
            if beta <= alpha:
                break
        return max_ev, best
    else:
        min_ev = float('inf')
        for m in moves:
            ev, _ = minimax(game, game.temp_move(b, m), depth - 1, alpha, beta, True)
            if ev < min_ev:
                min_ev, best = ev, m
            beta = min(beta, ev)
            if beta <= alpha:
                break
        return min_ev, best


def bot_move(game, diff):
    legal = game.get_legal(game.board, game.bot_col)
    if not legal:
        return None
    if diff == 1 and random.random() < 0.55:
        return random.choice(legal)
    d = 1 if diff == 1 else (2 if diff == 2 else 4)
    _, best_m = minimax(game, game.board, d, -float('inf'), float('inf'), True)
    return best_m






def build_piece_sprites():
    sprites = dict()
    hi_size = SQ_SIZE * 2
    font = pygame.font.SysFont('segoeuisymbol,dejavusans,arialunicode', int(hi_size * 0.78))
    for key in UNICODE_PIECES:
        is_white = (key[0] == 'w')
        p_type = key[1]
        solid_glyph = UNICODE_PIECES['b' + p_type]
        line_glyph = UNICODE_PIECES['w' + p_type]
        surf = pygame.Surface((hi_size, hi_size), pygame.SRCALPHA)
        cx, cy = hi_size // 2, hi_size // 2
        sh = font.render(solid_glyph, True, (0, 0, 0, 75))
        surf.blit(sh, sh.get_rect(center=(cx + 5, cy + 8)))
        outline_col = (34, 32, 30) if is_white else (20, 19, 18)
        for dx in (-4, -2, 0, 2, 4):
            for dy in (-4, -2, 0, 2, 4):
                if dx * dx + dy * dy <= 18:
                    out = font.render(solid_glyph, True, outline_col)
                    surf.blit(out, out.get_rect(center=(cx + dx, cy + dy)))
        body_col = (248, 248, 245) if is_white else (46, 44, 42)
        body = font.render(solid_glyph, True, body_col)
        surf.blit(body, body.get_rect(center=(cx, cy)))
        detail_col = (48, 46, 43) if is_white else (225, 225, 220)
        det = font.render(line_glyph, True, detail_col)
        surf.blit(det, det.get_rect(center=(cx, cy)))
        sprites[key] = pygame.transform.smoothscale(surf, (SQ_SIZE, SQ_SIZE))
    return sprites


def to_screen_rc(r, c, flip):
    return (ROWS - 1 - r, COLS - 1 - c) if flip else (r, c)


def draw_board(scr, game, sprites, c_font, sel, targets, anim=None):
    flip = (game.player_col == 'b')
    for r in range(ROWS):
        for c in range(COLS):
            sr, sc = to_screen_rc(r, c, flip)
            col = SQ_LIGHT if (r + c) % 2 == 0 else SQ_DARK
            if game.last_move and (r, c) in game.last_move:
                col = SQ_LAST
            if sel == (r, c):
                col = SQ_SEL
            if game.check_pos == (r, c):
                col = SQ_CHECK
            pygame.draw.rect(scr, col, (sc * SQ_SIZE, sr * SQ_SIZE, SQ_SIZE, SQ_SIZE))
            cc = SQ_DARK if (r + c) % 2 == 0 else SQ_LIGHT
            if sc == 0:
                scr.blit(c_font.render(str(ROWS - r), True, cc), (6, sr * SQ_SIZE + 5))
            if sr == ROWS - 1:
                scr.blit(c_font.render('abcde'[c], True, cc), (sc * SQ_SIZE + SQ_SIZE - 15, sr * SQ_SIZE + SQ_SIZE - 19))
            if (r, c) in targets:
                s = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
                if game.board[r][c] == '--':
                    pygame.draw.circle(s, (0, 0, 0, 42), (SQ_SIZE // 2, SQ_SIZE // 2), 16)
                else:
                    pygame.draw.circle(s, (0, 0, 0, 55), (SQ_SIZE // 2, SQ_SIZE // 2), SQ_SIZE // 2 - 4, 8)
                scr.blit(s, (sc * SQ_SIZE, sr * SQ_SIZE))
            p = game.board[r][c]
            if p != '--' and not (anim and anim['pos'] == (r, c)):
                sp = sprites[p]
                scr.blit(sp, sp.get_rect(center=(sc * SQ_SIZE + SQ_SIZE // 2, sr * SQ_SIZE + SQ_SIZE // 2)))
    if anim:
        sp = sprites[anim['p']]
        scr.blit(sp, sp.get_rect(center=(anim['x'], anim['y'])))

def draw_clock_box(scr, sec, is_active, x, y, clock_font):
    box = pygame.Rect(x, y, 86, 36)
    if sec <= 15.0:
        bg, fg = (185, 55, 50), TEXT_W
    elif is_active:
        bg, fg = (242, 242, 238), (25, 25, 25)
    else:
        bg, fg = (36, 35, 32), TEXT_M
    pygame.draw.rect(scr, bg, box, border_radius=6)
    t_surf = clock_font.render(fmt_time(sec), True, fg)
    scr.blit(t_surf, t_surf.get_rect(center=box.center))


def draw_side(scr, game, bot, sprites, t_font, s_font, clock_font, b_res, b_menu):
    pygame.draw.rect(scr, PANEL_DARK, (BOARD_SIZE, 0, SIDEBAR_W, HEIGHT))
    pygame.draw.line(scr, (52, 50, 46), (BOARD_SIZE, 0), (BOARD_SIZE, HEIGHT), 2)

    pygame.draw.rect(scr, CARD_BG, (BOARD_SIZE + 14, 18, SIDEBAR_W - 28, 86), border_radius=10)
    mini_b = pygame.transform.smoothscale(sprites[game.bot_col + 'K'], (44, 44))
    scr.blit(mini_b, (BOARD_SIZE + 20, 26))
    scr.blit(t_font.render(f"{bot['name']}", True, TEXT_W), (BOARD_SIZE + 68, 25))
    scr.blit(s_font.render(f"{bot['title']} • {bot['elo']}", True, BTN_GREEN), (BOARD_SIZE + 68, 49))
    if game.timed:
        b_sec = game.b_time if game.bot_col == 'b' else game.w_time
        draw_clock_box(scr, b_sec, (game.turn == game.bot_col and not game.game_over), BOARD_SIZE + SIDEBAR_W - 108, 60, clock_font)

    pygame.draw.rect(scr, CARD_BG, (BOARD_SIZE + 14, HEIGHT - 216, SIDEBAR_W - 28, 78), border_radius=10)
    mini_p = pygame.transform.smoothscale(sprites[game.player_col + 'K'], (44, 44))
    scr.blit(mini_p, (BOARD_SIZE + 20, HEIGHT - 208))
    side_lbl = 'Ты (Белые)' if game.player_col == 'w' else 'Ты (Чёрные)'
    scr.blit(t_font.render(side_lbl, True, TEXT_W), (BOARD_SIZE + 68, HEIGHT - 207))
    my_turn = (game.turn == game.player_col and not game.game_over)
    st = 'Твой ход' if my_turn else ('Думает...' if not game.game_over else 'Конец')
    scr.blit(s_font.render(st, True, BTN_GREEN if my_turn else TEXT_M), (BOARD_SIZE + 68, HEIGHT - 183))
    if game.timed:
        p_sec = game.w_time if game.player_col == 'w' else game.b_time
        draw_clock_box(scr, p_sec, my_turn, BOARD_SIZE + SIDEBAR_W - 108, HEIGHT - 182, clock_font)

    if game.game_over:
        pygame.draw.rect(scr, CARD_BG, (BOARD_SIZE + 14, 130, SIDEBAR_W - 28, 115), border_radius=12)
        pygame.draw.rect(scr, BTN_GREEN, (BOARD_SIZE + 14, 130, SIDEBAR_W - 28, 115), 2, border_radius=12)
        rt = pygame.font.SysFont('segoeui,arial', 25, bold=True).render(game.res_title, True, BTN_GREEN)
        rs = s_font.render(game.res_sub, True, TEXT_W)
        scr.blit(rt, rt.get_rect(center=(BOARD_SIZE + SIDEBAR_W // 2, 168)))
        scr.blit(rs, rs.get_rect(center=(BOARD_SIZE + SIDEBAR_W // 2, 208)))

    mx, my = pygame.mouse.get_pos()
    pygame.draw.rect(scr, BTN_HOVER if b_res.collidepoint(mx, my) else BTN_GREEN, b_res, border_radius=10)
    r_lbl = t_font.render('Новая партия', True, TEXT_W)
    scr.blit(r_lbl, r_lbl.get_rect(center=b_res.center))

    pygame.draw.rect(scr, CARD_HOVER if b_menu.collidepoint(mx, my) else BTN_GRAY, b_menu, border_radius=10)
    m_lbl = t_font.render('В меню', True, TEXT_W)
    scr.blit(m_lbl, m_lbl.get_rect(center=b_menu.center))


def draw_menu(scr, sprites, bot_idx, time_idx, side_choice, mx, my, h_font, t_font, s_font, b_play):
    scr.fill(BG_DARK)
    mini_sq = 44
    ox, oy = 46, 132
    pygame.draw.rect(scr, (24, 23, 21), (ox - 8, oy - 8, mini_sq * 5 + 16, mini_sq * 5 + 16), border_radius=12)
    flip_preview = (side_choice == 'b')
    for r in range(5):
        for c in range(5):
            sr, sc = to_screen_rc(r, c, flip_preview)
            col = SQ_LIGHT if (r + c) % 2 == 0 else SQ_DARK
            pygame.draw.rect(scr, col, (ox + sc * mini_sq, oy + sr * mini_sq, mini_sq, mini_sq))
            p = START_BOARD[r][c]
            if p != '--':
                sp = pygame.transform.smoothscale(sprites[p], (mini_sq, mini_sq))
                scr.blit(sp, (ox + sc * mini_sq, oy + sr * mini_sq))

    scr.blit(h_font.render('Chess 5×5', True, TEXT_W), (46, 36))
    scr.blit(s_font.render('Оффлайн-шахматы с ботами на ПК', True, BTN_GREEN), (48, 78))

    # Выбор цвета фигур слева под мини-доской
    scr.blit(t_font.render('Играть за:', True, TEXT_W), (46, 376))
    sides = [('w', 'Белых', 'wK'), ('b', 'Чёрных', 'bK'), ('rand', 'Случ.', 'wQ')]
    for i, (code, label, icon) in enumerate(sides):
        s_rect = pygame.Rect(46 + i * 76, 406, 70, 58)
        is_s = (side_choice == code)
        pygame.draw.rect(scr, CARD_HOVER if (is_s or s_rect.collidepoint(mx, my)) else CARD_BG, s_rect, border_radius=8)
        if is_s:
            pygame.draw.rect(scr, BTN_GREEN, s_rect, 2, border_radius=8)
        sp = pygame.transform.smoothscale(sprites[icon], (30, 30))
        scr.blit(sp, sp.get_rect(center=(s_rect.centerx, s_rect.y + 20)))
        lbl = pygame.font.SysFont('segoeui,arial', 11, bold=True).render(label, True, TEXT_W if is_s else TEXT_M)
        scr.blit(lbl, lbl.get_rect(center=(s_rect.centerx, s_rect.y + 45)))

    cx = 312
    cw = WIDTH - cx - 40
    scr.blit(t_font.render('1. Выбери соперника:', True, TEXT_W), (cx, 102))
    icons = ['wP', 'wN', 'wQ']
    for i, b in enumerate(BOTS):
        rect = pygame.Rect(cx, 130 + i * 80, cw, 70)
        is_sel = (i == bot_idx)
        bg = CARD_HOVER if (is_sel or rect.collidepoint(mx, my)) else CARD_BG
        pygame.draw.rect(scr, bg, rect, border_radius=10)
        if is_sel:
            pygame.draw.rect(scr, BTN_GREEN, rect, 2, border_radius=10)
        sp = pygame.transform.smoothscale(sprites[icons[i]], (48, 48))
        scr.blit(sp, (rect.x + 10, rect.y + 11))
        scr.blit(t_font.render(f"{b['name']} — {b['title']}", True, TEXT_W), (rect.x + 66, rect.y + 12))
        badge = pygame.Rect(rect.right - 68, rect.y + 12, 54, 20)
        pygame.draw.rect(scr, b['badge'], badge, border_radius=6)
        elo_s = pygame.font.SysFont('segoeui,arial', 12, bold=True).render(b['elo'], True, TEXT_W)
        scr.blit(elo_s, elo_s.get_rect(center=badge.center))
        scr.blit(s_font.render(b['desc'], True, TEXT_M), (rect.x + 66, rect.y + 39))

    scr.blit(t_font.render('2. Контроль времени:', True, TEXT_W), (cx, 376))
    btn_w = (cw - 20) // 3
    for i, tm in enumerate(TIME_MODES):
        t_rect = pygame.Rect(cx + i * (btn_w + 10), 404, btn_w, 40)
        is_t = (i == time_idx)
        pygame.draw.rect(scr, CARD_HOVER if (is_t or t_rect.collidepoint(mx, my)) else CARD_BG, t_rect, border_radius=8)
        if is_t:
            pygame.draw.rect(scr, BTN_GREEN, t_rect, 2, border_radius=8)
        lbl = s_font.render(tm['label'], True, TEXT_W if is_t else TEXT_M)
        scr.blit(lbl, lbl.get_rect(center=t_rect.center))

    pygame.draw.rect(scr, (72, 108, 38), (b_play.x, b_play.y + 4, b_play.w, b_play.h), border_radius=12)
    pygame.draw.rect(scr, BTN_HOVER if b_play.collidepoint(mx, my) else BTN_GREEN, b_play, border_radius=12)
    pt = pygame.font.SysFont('segoeui,arial', 21, bold=True).render('Играть', True, TEXT_W)
    scr.blit(pt, pt.get_rect(center=b_play.center))


def animate(scr, clock, game, m, bot, sprites, c_font, t_font, s_font, clock_font, b_res, b_menu):
    flip = (game.player_col == 'b')
    (r1, c1), (r2, c2) = m
    sr1, sc1 = to_screen_rc(r1, c1, flip)
    sr2, sc2 = to_screen_rc(r2, c2, flip)
    p = game.board[r1][c1]
    sx, sy = sc1 * SQ_SIZE + SQ_SIZE // 2, sr1 * SQ_SIZE + SQ_SIZE // 2
    ex, ey = sc2 * SQ_SIZE + SQ_SIZE // 2, sr2 * SQ_SIZE + SQ_SIZE // 2
    for f in range(1, 15):
        dt = clock.tick(60) / 1000.0
        game.tick_time(dt)
        pygame.event.pump()
        ease = 1 - (1 - f / 14) ** 2
        scr.fill(BG_DARK)
        draw_board(scr, game, sprites, c_font, None, list(), {'p': p, 'pos': (r1, c1), 'x': sx + (ex - sx) * ease, 'y': sy + (ey - sy) * ease})
        draw_side(scr, game, bot, sprites, t_font, s_font, clock_font, b_res, b_menu)
        pygame.display.flip()


def start_new_game(time_sec, side_choice):
    col = random.choice(['w', 'b']) if side_choice == 'rand' else side_choice
    return Chess5x5(time_sec, col)


def main():
    pygame.init()
    scr = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption('Chess 5x5 — Оффлайн')
    clock = pygame.time.Clock()
    sprites = build_piece_sprites()
    c_font = pygame.font.SysFont('segoeui,arial', 13, bold=True)
    h_font = pygame.font.SysFont('segoeui,arial', 34, bold=True)
    t_font = pygame.font.SysFont('segoeui,arial', 16, bold=True)
    s_font = pygame.font.SysFont('segoeui,arial', 13)
    clock_font = pygame.font.SysFont('consolas,segoeui,arial', 20, bold=True)

    state, bot_idx, time_idx, side_choice = 'MENU', 1, 0, 'w'
    game = start_new_game(None, 'w')
    sel, targets = None, list()
    b_res = pygame.Rect(BOARD_SIZE + 14, HEIGHT - 124, SIDEBAR_W - 28, 46)
    b_menu = pygame.Rect(BOARD_SIZE + 14, HEIGHT - 66, SIDEBAR_W - 28, 46)
    b_play = pygame.Rect(312, 462, WIDTH - 352, 54)

    while True:
        dt = clock.tick(60) / 1000.0
        mx, my = pygame.mouse.get_pos()
        if state == 'MENU':
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    cw = WIDTH - 352
                    for i in range(len(BOTS)):
                        if pygame.Rect(312, 130 + i * 80, cw, 70).collidepoint(mx, my):
                            bot_idx = i
                    btn_w = (cw - 20) // 3
                    for i in range(len(TIME_MODES)):
                        if pygame.Rect(312 + i * (btn_w + 10), 404, btn_w, 40).collidepoint(mx, my):
                            time_idx = i
                    for i, code in enumerate(['w', 'b', 'rand']):
                        if pygame.Rect(46 + i * 76, 406, 70, 58).collidepoint(mx, my):
                            side_choice = code
                    if b_play.collidepoint(mx, my):
                        game = start_new_game(TIME_MODES[time_idx]['sec'], side_choice)
                        sel, targets, state = None, list(), 'GAME'
            draw_menu(scr, sprites, bot_idx, time_idx, side_choice, mx, my, h_font, t_font, s_font, b_play)
            pygame.display.flip()
        else:
            bot = BOTS[bot_idx]
            game.tick_time(dt)
            flip = (game.player_col == 'b')
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    if b_res.collidepoint(mx, my):
                        game = start_new_game(TIME_MODES[time_idx]['sec'], side_choice)
                        sel, targets = None, list()
                    elif b_menu.collidepoint(mx, my):
                        state = 'MENU'
                    elif not game.game_over and game.turn == game.player_col and mx < BOARD_SIZE:
                        sc, sr = mx // SQ_SIZE, my // SQ_SIZE
                        r, c = to_screen_rc(sr, sc, flip)
                        if sel and (r, c) in targets:
                            m = (sel, (r, c))
                            sel, targets = None, list()
                            animate(scr, clock, game, m, bot, sprites, c_font, t_font, s_font, clock_font, b_res, b_menu)
                            game.apply(m)
                        elif game.board[r][c].startswith(game.player_col):
                            sel = (r, c)
                            legal_list = game.get_legal(game.board, game.player_col)
                            targets = [end for start, end in legal_list if start == sel]
                        else:
                            sel, targets = None, list()
            scr.fill(BG_DARK)
            draw_board(scr, game, sprites, c_font, sel, targets)
            draw_side(scr, game, bot, sprites, t_font, s_font, clock_font, b_res, b_menu)
            pygame.display.flip()
            if not game.game_over and game.turn == game.bot_col:
                pygame.time.wait(120)
                game.tick_time(0.12)
                if not game.game_over:
                    bm = bot_move(game, bot['id'])
                    if bm:
                        animate(scr, clock, game, bm, bot, sprites, c_font, t_font, s_font, clock_font, b_res, b_menu)
                        game.apply(bm)


if __name__ == '__main__':
    main()
