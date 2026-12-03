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

SPRITE name:CAPITANO, x:960.0, y:40.0, width:100.0, height:100.0
SPRITE name:PORTAL, x:960.0, y:3970.0, width:80.0, height:80.0, goto:2

# Pavimento base
PIATTAFORMA x:960.0, y:20.0, width:1920.0, height:40.0, color:BLUE

# Percorso verso l'alto (piattaforme a sinistra e a destra)
PIATTAFORMA x:400.0, y:170.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:1520.0, y:320.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:400.0, y:470.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:1520.0, y:620.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:400.0, y:770.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:1520.0, y:920.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:400.0, y:1070.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:1520.0, y:1220.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:400.0, y:1370.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:1520.0, y:1520.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:400.0, y:1670.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:1520.0, y:1820.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:400.0, y:1970.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:1520.0, y:2120.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:400.0, y:2270.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:1520.0, y:2420.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:400.0, y:2570.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:1520.0, y:2720.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:400.0, y:2870.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:1520.0, y:3020.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:400.0, y:3170.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:1520.0, y:3320.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:400.0, y:3470.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:1520.0, y:3620.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:400.0, y:3770.0, width:200.0, height:20.0, color:GRAY

# Piattaforma finale con il portale
PIATTAFORMA x:960.0, y:3960.0, width:400.0, height:80.0, color:YELLOW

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
