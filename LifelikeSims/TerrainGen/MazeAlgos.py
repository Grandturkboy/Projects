import pygame, sys, numpy as np, random, time
from collections import defaultdict
from pygame._sdl2.video import Window

# Importing pygui
sys.path.append("C:/Users/User/Documents/Programming/")  # This should be the path to the pygui file in order to import it
import pygui

# Setting up variables, window and GUI
pygame.init()
PROJECT_NAME = "Maze generator"
WIN = pygame.display.set_mode((1536, 800), pygame.RESIZABLE)
pygame.display.set_caption(PROJECT_NAME)
win = Window.from_display_module()
win.maximize()
WIDTH, HEIGHT = WIN.get_size()

FPS = 60
SIDEBAR = 200
gui = pygui.GUI(SIDEBAR, PROJECT_NAME)
PALETTE = np.array([(0, 0, 0), (100, 100, 100), (255, 255, 255), (255, 0, 0), (0, 255, 0)], dtype=np.uint8)
DIR_VEC = {1: (1, 0), 2: (0, 1), -1: (-1, 0), -2: (0, -1)}

gridCard = gui.add_section("Grid")
fps_label = gui.add_label(gridCard, "FPS: --")
xRatio = gui.add_slider(gridCard, "X ratio", 0.01, 1, 1, 0.01)
yRatio = gui.add_slider(gridCard, "Y ratio", 0.01, 1, 1, 0.01)
size = gui.add_slider(gridCard, "Cell size", 1, 10, 10, 1)
padding = gui.add_slider(gridCard, "Padding", 0, 25, 2, 1)

shouldStep = False

def stepBt():
    global shouldStep
    shouldStep = True

simCard = gui.add_section("Simulation")
speed = gui.add_slider(simCard, "Speed", 0, 10, 1, 1)
speedExponent = gui.add_slider(simCard, "Speed exponent", 0, 10, 1, 1)
algos = ["Backtracer", "Prims", "Ellers", "Kruskals", "AldousBroder", "Wilsons", "FractalDivision", "HuntAndKill", "GrowingTree", "Sidewinder", "BinaryTree"]
algo_sl = gui.add_slider(simCard, "", 0, len(algos) - 1, 0, 1)
GTOpt_sl = gui.add_slider(simCard, "GT mode:", 0, 5, 0, 1)
counter_lb = gui.add_label(simCard, "Counter:")
functionPerSec = gui.add_label(simCard, "Func/sec:")
elapsed = gui.add_label(simCard, "Elapsed:")
step_bt = gui.add_button(simCard, "Step", stepBt)

prevX, prevY, prevS, prevP, prevRule = 0, 0, 0, 0, 0
dGrid = None

class Maze:
    def __init__(self, ndx ,ndy):
        self.states = np.zeros((ndx, ndy), dtype=int)
        self.nx, self.ny = ndx // 2, ndy // 2
        self.lGrid = [[0] * self.ny for _ in range(self.nx)]
        self.start = time.time_ns()

    def getRandomCell(self):
        x = random.randrange(0, self.nx)
        y = random.randrange(0, self.ny)
        return x, y
    
    def getFreeDirs(self, x, y):
        neighbors = []
        if x + 1 < self.nx:
            if self.lGrid[x + 1][y] == 0: neighbors.append(1)
        if y + 1 < self.ny:
            if self.lGrid[x][y + 1] == 0: neighbors.append(2)
        if x - 1 >= 0:
            if self.lGrid[x - 1][y] == 0: neighbors.append(-1)
        if y - 1 >= 0:
            if self.lGrid[x][y - 1] == 0: neighbors.append(-2)
        return neighbors

    def getRandomFreeDir(self, x, y):
        neighbors = self.getFreeDirs(x, y)
        if neighbors:
            return random.choice(neighbors)
        else:
            return None

    def visitLogicCell(self, x, y):
        self.lGrid[x][y] = 1

    def visitStatesCell(self, x, y, set=None):
        if set != None:
            self.states[x, y] = set
        else:
            if self.states[x, y] < 2:
                self.states[x, y] += 1

    def carvePath(self, x, y, dir, set=None, lToo=True):
        xOff, yOff = getVectorsFromDir(dir)
        dx, dy = x*2 + 1, y*2 + 1

        if lToo: self.visitLogicCell(x + xOff, y + yOff)
        self.visitStatesCell(dx, dy, set)
        self.visitStatesCell(dx + xOff, dy + yOff, set)
        self.visitStatesCell(dx + 2*xOff, dy + 2*yOff, set)

        return xOff, yOff

    def addWall(self, x, y, d):
        dx, dy = x*2+1, y*2+1
        xOff, yOff = getVectorsFromDir(d)
        self.visitStatesCell(dx + xOff, dy + yOff, 0)
        self.visitStatesCell(dx + xOff - yOff, dy + yOff + xOff, 0)
        self.visitStatesCell(dx + xOff + yOff, dy + yOff - xOff, 0)

def getVectorsFromDir(dir):
    return DIR_VEC[dir]

def getDirFromPoints(p1, p2):
    x = p2[0] - p1[0]
    y = p2[1] - p1[1]
    if x == 1 and y == 0: dir = 1
    elif x == 0 and y == 1: dir = 2
    elif x == -1 and y == 0: dir = -1
    elif x == 0 and y == -1: dir = -2

    return dir

class Backtracer:
    def __init__(self, maze):
        self.maze = maze
        self.stack = []
        self.xPos, self.yPos = self.maze.getRandomCell()
        self.running = True
        self.counter = 0

    def step(self):
        dir = self.maze.getRandomFreeDir(self.xPos, self.yPos)

        if dir:
            type = 1
            self.stack.append(dir)
        else:
            type = 2
            if self.stack:
                dir = - self.stack[-1]
                self.stack.pop()
            else:
                self.running = False
                self.maze.visitStatesCell(self.xPos*2+1, self.yPos*2+1, 2)
                return

        x, y = self.maze.carvePath(self.xPos, self.yPos, dir, type)

        self.xPos += x
        self.yPos += y
        self.maze.states[self.xPos*2 + 1, self.yPos*2 + 1] = 3
        self.counter += 1

class Prims:
    def __init__(self, maze):
        self.maze = maze
        self.running = True
        self.counter = 0
        self.walls = []

        x, y = self.maze.getRandomCell()
        self.maze.visitLogicCell(x, y)
        self.addFreeWalls(x, y)

    def addFreeWalls(self, x, y):
        for d in self.maze.getFreeDirs(x, y):
            xOff, yOff = getVectorsFromDir(d)
            self.walls.append((x, y, d))
            self.maze.visitStatesCell((x + xOff) * 2 + 1, (y + yOff) * 2 + 1, 3)

    def step(self):
        while self.walls:
            i = random.randrange(len(self.walls))
            self.walls[i], self.walls[-1] = self.walls[-1], self.walls[i]
            x, y, d = self.walls.pop()

            xOff, yOff = getVectorsFromDir(d)
            if self.maze.lGrid[x + xOff][y + yOff] == 0:
                self.maze.carvePath(x, y, d, 2)
                self.addFreeWalls(x + xOff, y + yOff)
                self.counter += 1
                return
        self.running = False

class Ellers:
    def __init__(self, maze):
        self.maze = maze
        self.running = True
        self.counter = 0
        self.xPointer = 0
        self.yPointer = self.maze.ny - 1
        self.stage = 0
        self.downIds = set()

        self.rowSets = [i for i in range(self.maze.nx)]
        self.idCounter = self.maze.nx

    def mergeCellsHor(self, x):
        oldSet = self.rowSets[x + 1]
        newSet = self.rowSets[x]
        for ci, c in enumerate(self.rowSets):
            if c == oldSet:
                self.rowSets[ci] = newSet
        self.maze.carvePath(x, self.yPointer, 1, 2)

    def getDownIds(self):
        self.downIds = set()
        groups = defaultdict(list)
        for x, setId in enumerate(self.rowSets):
            groups[setId].append(x)
        for col in groups.values():
            k = max(1, round(random.randint(1, len(col)) * 0.5))
            chosen = random.sample(col, k)
            for id in chosen:
                self.downIds.add(id)

    def updateRow(self):
        for i in range(len(self.rowSets)):
            if i not in self.downIds:
                self.rowSets[i] = self.idCounter
                self.idCounter += 1

    def step(self):
        if self.stage % 2 == 0: # Carving horizontally
            if self.xPointer < self.maze.nx - 1:
                if self.rowSets[self.xPointer] != self.rowSets[self.xPointer + 1]:
                    if random.random() >= 0.5 or self.yPointer == 0:
                        self.mergeCellsHor(self.xPointer)

            if self.maze.lGrid[self.xPointer][self.yPointer] == 0:
                self.maze.visitLogicCell(self.xPointer, self.yPointer)
                self.maze.visitStatesCell(self.xPointer * 2 + 1, self.yPointer * 2 + 1, 2)

        else: # Carving vertically
            if self.xPointer == 0:
                self.getDownIds()

            if self.xPointer == self.maze.nx - 1:
                self.updateRow()

            if self.xPointer in self.downIds:
                self.maze.carvePath(self.xPointer, self.yPointer, -2, 2)

        if self.xPointer >= self.maze.nx - 1:
            if self.yPointer <= 0:
                self.running = False
            else:
                self.xPointer = 0
                if self.stage % 2 == 1:
                    self.yPointer -= 1
                self.stage += 1
        else:
            self.xPointer += 1

        self.counter += 1

class Kruskals:
    def __init__(self, maze):
        self.maze = maze
        self.running = True
        self.counter = 0
        self.parent = list(range(self.maze.nx * self.maze.ny))

        self.walls = []
        for w in range(self.maze.nx * self.maze.ny):
            x = w % self.maze.nx
            y = w // self.maze.nx
            if x < self.maze.nx - 1:
                self.walls.append([x, y, 1])
            if y < self.maze.ny - 1:
                self.walls.append([x, y, 2])

    def findRoot(self, i):
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def union(self, a, b):
        self.parent[self.findRoot(a)] = self.findRoot(b)

    def mergeCells(self, x, y, d):
        xOff, yOff = getVectorsFromDir(d)
        a = (y + yOff) * self.maze.nx + x + xOff
        b = y * self.maze.nx + x
        self.union(a, b)
        self.maze.carvePath(x, y, d, 2)

    def step(self):
        if self.walls:
            i = random.randint(0, len(self.walls) - 1)
            self.walls[i], self.walls[-1] = self.walls[-1], self.walls[i]
            x, y, d = self.walls.pop()
            xOff, yOff = getVectorsFromDir(d)
            if self.findRoot((y + yOff) * self.maze.nx + x + xOff) != self.findRoot(y * self.maze.nx + x):
                self.mergeCells(x, y, d)
        else:
            self.running = False

        self.counter += 1

class AldousBroder:
    def __init__(self, maze):
        self.maze = maze
        self.running = True
        self.counter = 0
        self.xPos, self.yPos = self.maze.getRandomCell()
        self.maze.visitLogicCell(self.xPos, self.yPos)
        self.maze.visitStatesCell(self.xPos * 2 + 1, self.yPos * 2 + 1, 3)
        self.unvisited = self.maze.nx * self.maze.ny

    def getValidDirs(self):
        dirs = []
        if self.xPos < self.maze.nx - 1:
            dirs.append(1)
        if self.xPos >= 1:
            dirs.append(-1)
        if self.yPos < self.maze.ny - 1:
            dirs.append(2)
        if self.yPos >= 1:
            dirs.append(-2)
        return dirs

    def step(self):
        d = random.choice(self.getValidDirs())
        xOff, yOff = getVectorsFromDir(d)

        if self.maze.lGrid[self.xPos + xOff][self.yPos + yOff] == 0:
            self.maze.carvePath(self.xPos, self.yPos, d, 2)
            self.unvisited -= 1
        else:
            self.maze.states[self.xPos * 2 + 1][self.yPos * 2 + 1] = 2

        if self.unvisited == 1:
            self.running = False

        if self.running: self.maze.states[(self.xPos + xOff) * 2 + 1][(self.yPos + yOff) * 2 + 1] = 3
        self.xPos += xOff
        self.yPos += yOff
        self.counter += 1

class Wilsons:
    def __init__(self, maze):
        self.maze = maze
        self.running = True
        self.counter = 0
        self.xPos, self.yPos = self.maze.getRandomCell()
        self.path = []
        self.unvisited = self.maze.nx * self.maze.ny
        self.end = (self.xPos, self.yPos)

        startX, startY = random.randint(0, self.maze.nx - 1), random.randint(0, self.maze.ny - 1)
        self.maze.visitLogicCell(startX, startY)
        self.maze.visitStatesCell(startX * 2 + 1, startY * 2 + 1, 2)

    def getDirs(self):
        dirs = []
        if self.path:
            if self.xPos < self.maze.nx - 1 and self.path[-1][2] != -1:
                dirs.append(1)
            if self.xPos >= 1 and self.path[-1][2] != 1:
                dirs.append(-1)
            if self.yPos < self.maze.ny - 1 and self.path[-1][2] != -2:
                dirs.append(2)
            if self.yPos >= 1 and self.path[-1][2] != 2:
                dirs.append(-2)
        else:
            if self.xPos < self.maze.nx - 1:
                dirs.append(1)
            if self.xPos >= 1:
                dirs.append(-1)
            if self.yPos < self.maze.ny - 1:
                dirs.append(2)
            if self.yPos >= 1:
                dirs.append(-2)
        
        return dirs

    def deleteLoop(self, i):
        for step in range(i, len(self.path)):
            self.maze.carvePath(self.path[step][0], self.path[step][1], self.path[step][2], 0, False)
        for _ in range(len(self.path) - i):
            self.path.pop()

    def fillPath(self):
        for p in self.path:
            self.maze.carvePath(p[0], p[1], p[2], 2)
            self.unvisited -= 1
        self.maze.visitLogicCell(self.end[0], self.end[1])
        self.path = []
        if self.unvisited <= 1: self.running = False
        while self.maze.lGrid[self.xPos][self.yPos] == 1 and self.running:
            self.xPos = random.randint(0, self.maze.nx - 1)
            self.yPos = random.randint(0, self.maze.ny - 1)
            self.end = (self.xPos, self.yPos)

    def step(self):
        d = random.choice(self.getDirs())
        xOff, yOff = getVectorsFromDir(d)

        i = None
        for ci, c in enumerate(self.path):
            if c[0] == self.xPos and c[1] == self.yPos:
                i = ci
                break
        if i != None:
            self.deleteLoop(i)

        self.path.append([self.xPos, self.yPos, d])
        self.maze.carvePath(self.xPos, self.yPos, d, 3, False)
        self.maze.visitStatesCell((self.xPos + xOff)*2 + 1, (self.yPos + yOff)*2 + 1, 4)
        self.xPos += xOff
        self.yPos += yOff

        if self.maze.lGrid[self.xPos][self.yPos] == 1:
            self.fillPath()

        self.counter += 1

class FractalDivision:
    def __init__(self, maze):
        self.maze = maze
        self.running = True
        self.counter = 0
        self.areas = [[0, 0, self.maze.nx, self.maze.ny]]

        for x in range(1, self.maze.nx * 2):
            for y in range(1, self.maze.ny * 2):
                self.maze.visitStatesCell(x, y, 2)

    def splitArea(self, area):
        length = area[2] - area[0]
        height = area[3] - area[1]
        if length >= 2 and height >= 2:
            if length >= height:
                splitInd = random.randint(area[0], area[2] - 2)
                leaveOut = random.randint(area[1], area[3] - 1)
                for i in range(area[1], area[3]):
                    if i != leaveOut:
                        self.maze.addWall(splitInd, i, 1)
                area1 = [area[0], area[1], splitInd + 1, area[3]]
                area2 = [splitInd + 1, area[1], area[2], area[3]]
            else:
                splitInd = random.randint(area[1], area[3] - 2)
                leaveOut = random.randint(area[0], area[2] - 1)
                for i in range(area[0], area[2]):
                    if i != leaveOut:
                        self.maze.addWall(i, splitInd, 2)
                area1 = [area[0], area[1], area[2], splitInd + 1]
                area2 = [area[0], splitInd + 1, area[2], area[3]]
            return area1, area2
        else:
            return None, None

    def step(self):
        area1, area2 = None, None
        while area1 == None and area2 == None:
            if self.areas:
                area1, area2 = self.splitArea(self.areas[-1])
                self.areas.pop()
                if area1 != None and area2 != None:
                    self.areas.append(area1)
                    self.areas.append(area2)
                self.counter += 1
            else:
                self.running = False
                return

class HuntAndKill:
    def __init__(self, maze):
        self.maze = maze
        self.running = True
        self.counter = 0
        self.xPos, self.yPos = 0, random.randint(0, self.maze.ny - 1)
        self.maze.visitLogicCell(self.xPos, self.yPos)
        self.startX = 0

    def checkNearCells(self, x, y):
        goodDirs = []
        if x + 1 < self.maze.nx:
            if self.maze.lGrid[x + 1][y] == 1:
                goodDirs.append(1)
        if x - 1 >= 0:
            if self.maze.lGrid[x - 1][y] == 1:
                goodDirs.append(-1)
        if y + 1 < self.maze.ny:
            if self.maze.lGrid[x][y + 1] == 1:
                goodDirs.append(2)
        if y - 1 >= 0:
            if self.maze.lGrid[x][y - 1] == 1:
                goodDirs.append(-2)
        return goodDirs

    def step(self):
        d = self.maze.getRandomFreeDir(self.xPos, self.yPos)
        if d:
            xOff, yOff = getVectorsFromDir(d)
            self.maze.carvePath(self.xPos, self.yPos, d, 2)
            self.xPos += xOff
            self.yPos += yOff
            self.maze.visitStatesCell(self.xPos*2+1, self.yPos*2+1, 3)
        else:
            self.maze.visitStatesCell(self.xPos*2+1, self.yPos*2+1, 2)
            for x in range(self.startX, self.maze.nx):
                clear = True
                for y in range(self.maze.ny):
                    if self.maze.lGrid[x][y] == 0:
                        clear = False
                        dirs = self.checkNearCells(x, y)
                        if dirs:
                            d = random.choice(dirs)
                            self.maze.carvePath(x, y, d, 2)
                            self.maze.visitLogicCell(x, y)
                            self.maze.visitStatesCell(x*2+1, y*2+1, 3)
                            self.xPos, self.yPos = x, y
                            return
                if clear: self.startX = x + 1
            self.running = False

        self.counter += 1

class GrowingTree:
    def __init__(self, maze):
        self.maze = maze
        self.running = True
        self.counter = 0

        self.cells = []
        x, y = self.maze.getRandomCell()
        self.maze.visitLogicCell(x, y)
        d = self.maze.getRandomFreeDir(x, y)
        self.maze.carvePath(x, y, d, 3)
        self.cells.append([x, y, d])

    def step(self):
        if self.cells:
            if GTOpt_sl.value == 0:
                cellInd = random.randint(0, len(self.cells) - 1)
            elif GTOpt_sl.value == 1 or GTOpt_sl.value == 4:
                cellInd = 0
            elif GTOpt_sl.value == 2:
                cellInd = -1
            elif GTOpt_sl.value == 3 or GTOpt_sl.value == 5:
                cellInd = (len(self.cells)-1) // 2

            cell = self.cells[cellInd]
            xOff, yOff = getVectorsFromDir(cell[2])
            d = self.maze.getRandomFreeDir(cell[0] + xOff, cell[1] + yOff)
            if d:
                self.maze.carvePath(cell[0] + xOff, cell[1] + yOff, d, 3)
                self.cells.append([cell[0] + xOff, cell[1] + yOff, d])
            else:
                self.maze.carvePath(cell[0], cell[1], cell[2], 2)
                if GTOpt_sl.value == 4 or GTOpt_sl.value == 5:
                    self.cells.pop(cellInd)
                else:
                    self.cells[cellInd], self.cells[-1] = self.cells[-1], self.cells[cellInd]
                    self.cells.pop()
        else:
            self.running = False

        self.counter += 1

class Sidewinder:
    def __init__(self, maze):
        self.maze = maze
        self.running = True
        self.counter = 0
        self.xPos, self.yPos = 0, self.maze.ny - 1
        self.currentSet = [0]

    def step(self):
        if self.yPos == self.maze.ny - 1:
            if self.xPos != self.maze.nx - 1:
                self.maze.carvePath(self.xPos, self.yPos, 1, 2)
        else:
            connect = True if random.random() > 0.5 else False
            if connect:
                if self.xPos != self.maze.nx - 1:
                    self.maze.carvePath(self.xPos, self.yPos, 1, 2)
                    self.currentSet.append(self.xPos)
            if not connect or self.xPos == self.maze.nx - 1:
                self.maze.carvePath(random.choice(self.currentSet), self.yPos, 2, 2)
                self.currentSet = [self.xPos + 1]

        if self.xPos >= self.maze.nx - 1:
            if self.yPos <= 0:
                self.running = False
            else:
                self.xPos = 0
                self.yPos -= 1
                self.currentSet = [0]
        else:
            self.xPos += 1

        self.counter += 1

class BinaryTree:
    def __init__(self, maze):
        self.maze = maze
        self.running = True
        self.counter = 0
        self.xPos, self.yPos = 0, self.maze.ny - 1

    def step(self):
        dir = random.random()
        if self.xPos == self.maze.nx - 1: dir = 0
        if self.yPos == 0: dir = 1
        if dir > 0.5:
            self.maze.carvePath(self.xPos, self.yPos, 1, 2)
        else:
            self.maze.carvePath(self.xPos, self.yPos, -2, 2)

        if self.xPos == self.maze.nx - 2 and self.yPos == 0: self.running = False
        if self.xPos >= self.maze.nx - 1:
            if self.yPos > 0:
                self.xPos = 0
                self.yPos -= 1
        else:
            self.xPos += 1

        self.counter += 1

def getGrids():
    global dGrid, ndx, ndy, maze, algo

    x = xRatio.value
    y = yRatio.value
    if x > y:
        y = y / x; x = 1
    elif y > x:
        x = x / y; y = 1
    else:
        x = 1; y = 1
        
    s = size.value
    width = (WIDTH - SIDEBAR) * x
    height = HEIGHT * y
    p = int(padding.value / s * 30)
    ndx = max(1, int((width // s) - p))
    ndy = max(1, int((height // s) - p))
    ndx = max(2, 2 * (ndx // 2)) + 1; ndy = max(2, 2 * (ndy // 2)) + 1

    startX = SIDEBAR + (WIDTH - SIDEBAR) / 2 - (s * ndx) / 2
    startY = HEIGHT / 2 + (s * ndy) / 2 - s
    
    i = np.arange(ndx)[:, None]
    j = np.arange(ndy)[None, :]
    dGrid = np.empty((ndx, ndy, 2), dtype=int)
    dGrid[..., 0] = startX + i * s
    dGrid[..., 1] = startY - j * s

    maze = Maze(ndx, ndy)

    if algo_sl.value == 0:
        algo = Backtracer(maze)
    elif algo_sl.value == 1:
        algo = Prims(maze)
    elif algo_sl.value == 2:
        algo = Ellers(maze)
    elif algo_sl.value == 3:
        algo = Kruskals(maze)
    elif algo_sl.value == 4:
        algo = AldousBroder(maze)
    elif algo_sl.value == 5:
        algo = Wilsons(maze)
    elif algo_sl.value == 6:
        algo = FractalDivision(maze)
    elif algo_sl.value == 7:
        algo = HuntAndKill(maze)
    elif algo_sl.value == 8:
        algo = GrowingTree(maze)
    elif algo_sl.value == 9:
        algo = Sidewinder(maze)
    elif algo_sl.value == 10:
        algo = BinaryTree(maze)


def logic():
    global prevX, prevY, prevS, prevP, prevRule, dGrid, algo

    if xRatio.value != prevX or yRatio.value != prevY or size.value != prevS or padding.value != prevP or algo_sl.value != prevRule:
        prevX, prevY, prevS, prevP, prevRule = xRatio.value, yRatio.value, size.value, padding.value, algo_sl.value
        algo_sl.label = f"Algo:{algos[algo_sl.value]}"
        getGrids()

    if algo.running: 
        for _ in range(speed.value**speedExponent.value):
            algo.step()
            if not algo.running: break
        counter_lb.text = f"Counter:{algo.counter}"
        functionPerSec.text = f"Func/sec:{round(algo.counter/(time.time_ns() - maze.start) * 10e8)}"
        elapsed.text = f"Elapsed {round((time.time_ns() - maze.start) / 10e8, 3)}"
    
    global shouldStep
    if shouldStep and algo.running:
        algo.step()
        shouldStep = False

    if algo_sl.value != 8:
        GTOpt_sl.label = "Not using GT"
    else:
        if GTOpt_sl.value == 0:
            GTOpt_sl.label = "GT mode: random"
        elif GTOpt_sl.value == 1:
            GTOpt_sl.label = "GT mode: fakeOldest"
        elif GTOpt_sl.value == 2:
            GTOpt_sl.label = "GT mode: youngest"
        elif GTOpt_sl.value == 3:
            GTOpt_sl.label = "GT mode: fakeMiddle"
        elif GTOpt_sl.value == 4:
            GTOpt_sl.label = "GT mode: trueOldest"
        elif GTOpt_sl.value == 5:
            GTOpt_sl.label = "GT mode: trueMiddle"

def drawWin():
    canvas = pygame.Rect(SIDEBAR, 0, WIDTH - SIDEBAR, HEIGHT)
    WIN.fill((30, 36, 54), canvas)

    s = int(size.value)
    rgb = PALETTE[maze.states][:, ::-1]
    surf = pygame.surfarray.make_surface(rgb)
    surf = pygame.transform.scale(surf, (ndx * s, ndy * s))
    WIN.blit(surf, (dGrid[0, 0, 0], dGrid[0, ndy - 1, 1]))

def main():
    clock = pygame.time.Clock()
    running = True
    
    getGrids()

    while running:
        delta = clock.tick(FPS) / 1000 
        fps_label.text = f"FPS: {int(clock.get_fps())}"
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT: running = False
            gui.handle_event(event)
        
        logic()
        drawWin()
        gui.draw(WIN)
        pygame.display.flip()
        if not running: pygame.quit()

if __name__ == "__main__":
    main()
