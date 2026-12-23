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

## GAME
show_legend: true

## SERGENTE
width:100
height:100
speed:2
patrol_range:300
shoot_interval:1.5
bullet_speed:7
view_range_x:600
view_range_y:80
# Levels settings

## level
id=1
lenght: 1920
height: 4000
backgroundtype: texture
backgroundtexture: images\brick1.png

SPRITE name:CAPITANO, x:960.0, y:90.0, width:100.0, height:100.0
SPRITE name:PORTAL, x:895.2710762286733, y:3780.2514910230457, width:80.0, height:80.0, goto:2
SPRITE name:SERGENTE, x:1307.0760937500004, y:499.19023250000055
SPRITE name:SERGENTE, x:1060.8160137500004, y:868.5803524999999
SPRITE name:SERGENTE, x:1046.8239637500003, y:1058.8722325

PIATTAFORMA x:960.0, y:20.0, width:1920.0, height:40.0, color:BLUE
PIATTAFORMA x:1180.0, y:173.0, width:298.0, height:28.0, color:GRAY
PIATTAFORMA x:913.0, y:317.5, width:191.0, height:19.0, color:RED
PIATTAFORMA x:1422.2664043275324, y:453.5, width:863.5328086550649, height:26.15321116614416, color:GREEN
PIATTAFORMA x:1809.5071000000003, y:543.1818999999998, width:143.0, height:27.0, color:BLUE
PIATTAFORMA x:1596.179, y:619.9801, width:211.0, height:26.0, color:ORANGE
PIATTAFORMA x:1111.1243673900326, y:658.6441, width:669.1808652199354, height:5.0, color:PURPLE
PIATTAFORMA x:793.0085626400324, y:1012.0, width:888.9828747199351, height:5.0, color:PINK
PIATTAFORMA x:833.0, y:1158.0, width:140.0, height:32.0, color:BROWN
PIATTAFORMA x:1088.0, y:1303.5, width:332.0, height:35.0, color:CYAN
PIATTAFORMA x:750.0, y:1454.0, width:340.0, height:26.0, color:MAGENTA
PIATTAFORMA x:1077.0, y:1598.5, width:169.0, height:17.0, color:GRAY
PIATTAFORMA x:886.0, y:1743.0, width:289.0, height:22.0, color:RED
PIATTAFORMA x:1140.0, y:1888.0, width:140.0, height:22.0, color:GREEN
PIATTAFORMA x:935.0, y:2026.5, width:217.0, height:23.0, color:BLUE
PIATTAFORMA x:1231.0, y:2164.0, width:282.0, height:26.0, color:ORANGE
PIATTAFORMA x:1010.0, y:2304.0, width:214.0, height:26.0, color:PURPLE
PIATTAFORMA x:1243.0, y:2447.5, width:291.0, height:23.0, color:PINK
PIATTAFORMA x:1045.0, y:2583.5, width:275.0, height:35.0, color:BROWN
PIATTAFORMA x:1268.0, y:2735.0, width:256.0, height:22.0, color:CYAN
PIATTAFORMA x:1047.0, y:2879.5, width:238.0, height:27.0, color:MAGENTA
PIATTAFORMA x:1296.0, y:3016.0, width:283.0, height:32.0, color:GRAY
PIATTAFORMA x:1060.0, y:3165.5, width:295.0, height:25.0, color:RED
PIATTAFORMA x:1254.0, y:3312.0, width:178.0, height:16.0, color:GREEN
PIATTAFORMA x:994.0, y:3456.5, width:222.0, height:23.0, color:BLUE
PIATTAFORMA x:1190.0, y:3597.5, width:174.0, height:33.0, color:ORANGE
PIATTAFORMA x:930.0, y:3740.5, width:174.0, height:35.0, color:PURPLE
PIATTAFORMA x:630.1071315300649, y:728.0481103338559, width:200.0, height:20.0, color:RED
PIATTAFORMA x:1289.7139472800648, y:811.202341083856, width:997.8698485, height:5.0, color:RED
PIATTAFORMA x:1424.9954920300647, y:925.9656575838555, width:200.0, height:20.0, color:RED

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
