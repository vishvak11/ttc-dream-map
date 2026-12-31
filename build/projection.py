import math
LON0,LAT0=-79.4,43.7
KX=111320*math.cos(math.radians(LAT0));KY=111130
P=lambda lo,la:((lo-LON0)*KX,(la-LAT0)*KY)
INV=lambda x,y:(LON0+x/KX,LAT0+y/KY)
