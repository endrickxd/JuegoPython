import pygame
import sys
import random
import os


ANCHO, ALTO = 800, 600
FPS = 60
RENDER_W, RENDER_H = ANCHO // 2, ALTO // 2
COLOR_FONDO = (12, 14, 20)
COLOR_TEXTO = (235, 235, 235)

RADIO_BOLA = 8
VEL_BOLA_INICIAL = 5

PALETA_W, PALETA_H = 110, 16
PALETA_Y_OFFSET = 40
VEL_PALETA = 9

BRICK_FILAS = 6
BRICK_COLS = 10
BRICK_W = 70
BRICK_H = 22
BRICK_GAP = 8
BRICK_TOP_OFFSET = 50

BRICK_COLORS = [
    (0, 255, 170),
    (255, 50, 200),
    (0, 200, 255),
    (255, 210, 0),
    (140, 255, 120),
    (255, 120, 120),
]

POWERUP_SIZE = 20
POWERUP_SPEED = 4
POWERUP_TYPES = ["expand", "shrink", "life"]

ASSETS_DIR = os.path.join(os.path.dirname(__file__), "assets")
MUSIC_PATH = os.path.join(ASSETS_DIR, "ChunliTheme.mp3")



class Bola:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.vx = VEL_BOLA_INICIAL
        self.vy = -VEL_BOLA_INICIAL
        self.radio = RADIO_BOLA

    def rect(self):
        return pygame.Rect(int(self.x - self.radio), int(self.y - self.radio), self.radio*2, self.radio*2)

    def mover(self):
        self.x += self.vx
        self.y += self.vy

        if self.x - self.radio <= 0:
            self.x = self.radio
            self.vx *= -1
        elif self.x + self.radio >= RENDER_W:
            self.x = RENDER_W - self.radio
            self.vx *= -1
        if self.y - self.radio <= 0:
            self.y = self.radio
            self.vy *= -1

    def dibujar(self, surf):
        pygame.draw.circle(surf, (240,240,240), (int(self.x), int(self.y)), self.radio)


class Paleta:
    def __init__(self):
        self.w, self.h = PALETA_W, PALETA_H
        self.x = (RENDER_W - self.w)//2
        self.y = RENDER_H - PALETA_Y_OFFSET
        self.vel = VEL_PALETA

    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), self.w, self.h)

    def mover(self, izq, der):
        if izq: self.x -= self.vel
        if der: self.x += self.vel
        self.x = max(0, min(RENDER_W - self.w, self.x))

    def dibujar(self, surf):
        pygame.draw.rect(surf, (230,230,230), self.rect(), border_radius=4)


class PowerUp:
    def __init__(self, x, y, tipo):
        self.x = x - POWERUP_SIZE//2
        self.y = y - POWERUP_SIZE//2
        self.tipo = tipo
        self.rect = pygame.Rect(self.x, self.y, POWERUP_SIZE, POWERUP_SIZE)

    def mover(self):
        self.y += POWERUP_SPEED
        self.rect.y = int(self.y)

    def dibujar(self, surf):
        colores = {"expand": (0,255,0), "shrink": (255,0,0), "life": (0,140,255)}
        pygame.draw.rect(surf, colores[self.tipo], self.rect, border_radius=4)



def crear_ladrillos():
    ladrillos = []
    total_w = BRICK_COLS*BRICK_W + (BRICK_COLS-1)*BRICK_GAP
    start_x = (RENDER_W - total_w)//2
    for fila in range(BRICK_FILAS):
        for col in range(BRICK_COLS):
            x = start_x + col*(BRICK_W+BRICK_GAP)
            y = BRICK_TOP_OFFSET + fila*(BRICK_H+BRICK_GAP)
            rect = pygame.Rect(x,y,BRICK_W,BRICK_H)
            color = BRICK_COLORS[fila % len(BRICK_COLORS)]
            ladrillos.append([rect,color])
    return ladrillos


def colision_bola_paleta(bola, paleta):
    if bola.rect().colliderect(paleta.rect()) and bola.vy > 0:
        px = paleta.rect().centerx
        dist = (bola.x - px) / (paleta.w/2)
        dist = max(-1.0, min(1.0, dist))
        velocidad = (abs(bola.vx) + abs(bola.vy))/2
        bola.vx = velocidad*1.6*dist
        bola.vy *= -1
        bola.y = paleta.y - bola.radio - 1


def colision_bola_ladrillos(bola, ladrillos, powerups):
    for i,(rect,color) in enumerate(ladrillos):
        if bola.rect().colliderect(rect):
            if abs(bola.x - rect.left) < 10 or abs(bola.x - rect.right) < 10:
                bola.vx *= -1
            else:
                bola.vy *= -1

            if random.random() < 0.2:
                tipo = random.choice(POWERUP_TYPES)
                powerups.append(PowerUp(rect.centerx, rect.centery, tipo))
            ladrillos.pop(i)
            return True
    return False


def texto_centrado(surf, fuente, texto, y, color=COLOR_TEXTO):
    render = fuente.render(texto, True, color)
    rect = render.get_rect(center=(RENDER_W//2, y))
    surf.blit(render, rect)


def aplicar_scanlines(dest_surface):
    step = 5
    line = pygame.Surface((ANCHO,1), pygame.SRCALPHA)
    line.fill((0,0,0,30))
    for y in range(0, ALTO, step):
        dest_surface.blit(line, (0,y))


def aplicar_vineta(dest_surface):
    overlay = pygame.Surface((ANCHO,ALTO), pygame.SRCALPHA)
    pygame.draw.rect(overlay,(0,0,0,70),(0,0,ANCHO,ALTO),20,border_radius=60)
    dest_surface.blit(overlay,(0,0))


def dibujar_marco_tv(dest_surface):
    pygame.draw.rect(dest_surface,(40,40,45),(12,12,ANCHO-24,ALTO-24),6,border_radius=24)


def flicker_alpha():
    return random.randint(230,255)


class Juego:
    def __init__(self):
        pygame.init()
        pygame.mixer.init()
        pygame.display.set_caption("Rompe Kreta")
        self.pantalla = pygame.display.set_mode((ANCHO,ALTO))
        self.clock = pygame.time.Clock()

        self.fuente = pygame.font.SysFont("Courier New",18,bold=True)
        self.fuente_med = pygame.font.SysFont("Courier New",24,bold=True)
        self.fuente_grande = pygame.font.SysFont("Courier New",42,bold=True)

        ruta_musica = r"assets\Zan.mp3"
        try:
            if os.path.exists(ruta_musica):
                pygame.mixer.music.load(ruta_musica)
                pygame.mixer.music.set_volume(0.6)
                pygame.mixer.music.play(-1)
            else:
                print(f"[Aviso] No se encontró la música: {ruta_musica}")
        except Exception as e:
            print("[Aviso] No se pudo reproducir la música:", e)

        self.render = pygame.Surface((RENDER_W,RENDER_H))
        self.estado = "MENU"
        self.reiniciar()


    def reiniciar(self):
        self.paleta = Paleta()
        self.bola = Bola(self.paleta.x+self.paleta.w//2, self.paleta.y-RADIO_BOLA-2)
        self.ladrillos = crear_ladrillos()
        self.en_juego = False
        self.game_over = False
        self.victoria = False
        self.puntaje = 0
        self.vidas = 3
        self.powerups = []

    def lanzar_si_pegada(self):
        if not self.en_juego and not self.game_over:
            self.en_juego = True
            self.bola.vx = VEL_BOLA_INICIAL*0.8
            self.bola.vy = -VEL_BOLA_INICIAL

    def actualizar(self):
        teclas = pygame.key.get_pressed()
        self.paleta.mover(teclas[pygame.K_LEFT] or teclas[pygame.K_a],
                          teclas[pygame.K_RIGHT] or teclas[pygame.K_d])

        if not self.en_juego:
            self.bola.x = self.paleta.x+self.paleta.w//2
            self.bola.y = self.paleta.y-self.bola.radio-2
        else:
            self.bola.mover()
            vy_antes = self.bola.vy
            colision_bola_paleta(self.bola, self.paleta)
            if vy_antes == self.bola.vy and self.bola.y - self.bola.radio > RENDER_H:
                self.vidas -= 1
                if self.vidas <= 0:
                    self.game_over=True; self.en_juego=False
                else:
                    self.en_juego=False
            if colision_bola_ladrillos(self.bola, self.ladrillos, self.powerups):
                self.puntaje += 10

            for p in self.powerups[:]:
                p.mover()
                if p.rect.colliderect(self.paleta.rect()):
                    if p.tipo=="expand":
                        self.paleta.w=min(self.paleta.w+40,RENDER_W//1.2)
                    elif p.tipo=="shrink":
                        self.paleta.w=max(40,self.paleta.w-40)
                    elif p.tipo=="life":
                        self.vidas+=1
                    self.powerups.remove(p)
                elif p.y > RENDER_H:
                    self.powerups.remove(p)

            if not self.ladrillos:
                self.victoria=True; self.en_juego=False

    def dibujar_menu(self):
        self.render.fill(COLOR_FONDO)
        colores = [(0,255,170),(255,50,200),(0,200,255),(255,210,0)]
        color_titulo = random.choice(colores)
        texto_centrado(self.render,self.fuente_grande,"ROMPE Kreta",RENDER_H//2-60,color_titulo)
        texto_centrado(self.render,self.fuente_med,"ENTER para jugar",RENDER_H//2+10,(200,255,230))
        texto_centrado(self.render,self.fuente,"ESC para salir",RENDER_H//2+50,(180,200,220))
        self.blit_con_crt()

    def dibujar_juego(self):
        self.render.fill(COLOR_FONDO)
        hud=self.fuente_med.render(f"Puntos:{self.puntaje}  Vidas:{self.vidas}",True,(220,255,235))
        self.render.blit(hud,(10,6))
        for rect,color in self.ladrillos: pygame.draw.rect(self.render,color,rect,border_radius=4)
        self.paleta.dibujar(self.render)
        self.bola.dibujar(self.render)
        for p in self.powerups: p.dibujar(self.render)
        if not self.en_juego and not self.game_over and not self.victoria:
            texto_centrado(self.render,self.fuente,"ESPACIO para lanzar",RENDER_H//2)
        if self.game_over:
            texto_centrado(self.render,self.fuente_grande,"GAME OVER",RENDER_H//2-20,(255,80,100))
        if self.victoria:
            texto_centrado(self.render,self.fuente_grande,"¡VICTORIA!",RENDER_H//2-20,(0,255,170))
        self.blit_con_crt()

    def blit_con_crt(self):
        esc=pygame.transform.scale(self.render,(ANCHO,ALTO))
        esc.set_alpha(flicker_alpha())
        self.pantalla.blit(esc,(0,0))
        aplicar_scanlines(self.pantalla)
        aplicar_vineta(self.pantalla)
        dibujar_marco_tv(self.pantalla)
        pygame.display.flip()

    def bucle(self):
        while True:
            for ev in pygame.event.get():
                if ev.type==pygame.QUIT: 
                    pygame.quit(); sys.exit()
                if ev.type==pygame.KEYDOWN:
                    if ev.key==pygame.K_ESCAPE:
                        pygame.quit(); sys.exit()
                    if self.estado=="MENU" and ev.key==pygame.K_RETURN:
                        self.estado="PLAYING"
                    if self.estado=="PLAYING":
                        if ev.key==pygame.K_SPACE: self.lanzar_si_pegada()
                        if ev.key==pygame.K_r: self.reiniciar()

            if self.estado=="MENU":
                self.dibujar_menu()
            elif self.estado=="PLAYING":
                self.actualizar()
                self.dibujar_juego()

            self.clock.tick(FPS)


if __name__=="__main__":
    Juego().bucle()
