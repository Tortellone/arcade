# Sprites settings

## CAPITANO
walk.speed:5
run.speed:10
width:100
height:100

## UFO
speed:2
shoot.interval:2.0
bullet.speed: 5
width:96
height:96

## BULLET_PLASMA
speed:20
width:40
height:20

## BULLET_ENERGY
width:40
height:40
# Levels settings

## level
id=1
lenght: 1920
height: 4000
backgroundtype: texture
backgroundtexture: images\brick1.png

SPRITE name:CAPITANO, x:960.0, y:90.0, width:100.0, height:100.0
SPRITE name:PORTAL, x:960.0, y:3940.0, width:80.0, height:80.0, goto:2

# Pavimento base
PIATTAFORMA x:960.0, y:20.0, width:1920.0, height:40.0, color:BLUE

# Percorso verso l'alto (piattaforme irregolari e raggiungibili saltando)
PIATTAFORMA x:1247.0, y:215.5, width:176.0, height:29.0, color:GRAY
PIATTAFORMA x:917.0, y:336.5, width:191.0, height:15.0, color:RED
PIATTAFORMA x:1137.0, y:465.0, width:298.0, height:28.0, color:GREEN
PIATTAFORMA x:870.0, y:598.5, width:191.0, height:19.0, color:BLUE
PIATTAFORMA x:1105.0, y:737.5, width:315.0, height:25.0, color:ORANGE
PIATTAFORMA x:899.0, y:874.5, width:143.0, height:27.0, color:PURPLE
PIATTAFORMA x:1103.0, y:1004.0, width:211.0, height:26.0, color:PINK
PIATTAFORMA x:769.0, y:1127.0, width:187.0, height:16.0, color:BROWN
PIATTAFORMA x:1066.0, y:1293.0, width:257.0, height:18.0, color:CYAN
PIATTAFORMA x:790.0, y:1456.0, width:140.0, height:32.0, color:MAGENTA
PIATTAFORMA x:1045.0, y:1584.5, width:332.0, height:35.0, color:GRAY
PIATTAFORMA x:707.0, y:1739.0, width:340.0, height:26.0, color:RED
PIATTAFORMA x:1034.0, y:1883.5, width:169.0, height:17.0, color:GREEN
PIATTAFORMA x:843.0, y:2010.0, width:289.0, height:22.0, color:BLUE
PIATTAFORMA x:1097.0, y:2133.0, width:140.0, height:22.0, color:ORANGE
PIATTAFORMA x:892.0, y:2260.5, width:217.0, height:23.0, color:PURPLE
PIATTAFORMA x:1188.0, y:2397.0, width:282.0, height:26.0, color:PINK
PIATTAFORMA x:967.0, y:2533.0, width:214.0, height:26.0, color:BROWN
PIATTAFORMA x:1200.0, y:2685.5, width:291.0, height:23.0, color:CYAN
PIATTAFORMA x:841.0, y:2851.5, width:294.0, height:35.0, color:MAGENTA
PIATTAFORMA x:1039.0, y:2974.5, width:275.0, height:35.0, color:GRAY
PIATTAFORMA x:816.0, y:3125.0, width:256.0, height:22.0, color:RED
PIATTAFORMA x:1037.0, y:3261.5, width:238.0, height:27.0, color:GREEN
PIATTAFORMA x:788.0, y:3431.0, width:283.0, height:32.0, color:BLUE
PIATTAFORMA x:1024.0, y:3590.5, width:295.0, height:25.0, color:ORANGE
PIATTAFORMA x:830.0, y:3752.0, width:178.0, height:16.0, color:PURPLE

# Piattaforma finale con il portale per il livello 2
PIATTAFORMA x:960.0, y:3900.0, width:400.0, height:80.0, color:YELLOW

## level
id=2
lenght: 1920
height: 3000
backgroundtype: parallax
parallaximage 1: images\city_1.png
parallaximage 2: images\city_2.png
parallaximage 3: images\city_3.png
parallaximage 4: images\city_4.png
parallaximage 5: images\city_5.png
parallaximage 6: images\city_6.png
parallaximage 7: images\city_7.png
parallaximage 8: images\city_8.png

SPRITE name:CAPITANO, x:907.9835312499999, y:241.7953687500002
SPRITE name:UFO, x:2000.0, y:880.0
SPRITE name:PORTAL, x:1860.0, y:250.0, goto:3
SPRITE name:PORTAL, x:45.0, y:252.0, goto:1

PIATTAFORMA x:950.9448839140623, y:187.81977328125026, width:1897.8897678281246, height:18.819773281250264, color:RED

## level
id=3
lenght: 1920
height: 3000
backgroundtype: parallax
parallaximage 1: images\mountains_1.png
parallaximage 2: images\mountains_2.png
parallaximage 3: images\mountains_3.png
parallaximage 4: images\mountains_4.png
parallaximage 5: images\mountains_5.png

SPRITE name:CAPITANO, x:50.0, y:250.0
SPRITE name:UFO, x:2000.0, y:880.0
SPRITE name:PORTAL, x:1860.0, y:250.0, goto:4

PIATTAFORMA x:945.1311576086955, y:189.83712989130436, width:1883.9863749999995, height:20.0, color:RED

## level
id=4
lenght: 1920
height: 3000
backgroundtype: image
backgroundimage: images\parallax_forest_1.png

SPRITE name:CAPITANO, x:50.0, y:250.0
SPRITE name:UFO, x:960.0, y:880.0

PIATTAFORMA x:948.7728843749996, y:189.11923750000017, width:1892.7314062499995, height:20.0, color:RED
