import mysql.connector
import geojson
import ee
import json
import csv

# returns a connection to our db
# ---------------- Waterfluence -------------------------
def connectToWaterfluence():
    return mysql.connector.connect(
      host="localhost",
      user="homestead",
      password="secret",
      port="33060",
      database="waterfluence_dev"
    )

def grabAllShrubsFromAgency(agency):
    db = connectToWaterfluence()
    cursor = db.cursor()

    query = ("SELECT Site.SiteID, PolygonID, Area, ST_AsGeoJSON(Polygon) FROM Controller_Polygon "
             "INNER JOIN Site_Map on Site_Map.MapID = Controller_Polygon.MapID "
             "INNER JOIN Site on Site_Map.SiteID = Site.SiteID "
             "WHERE Site.WaterAgency = %s "
             "AND Site_Map.EndDate is NULL "
             "AND Controller_Polygon.LandType = %s "
             "LIMIT 20"
             )

    cursor.execute(query, (agency, 'shrub'))

    ee = connectToGEE()
    classifier = generateClassifier(ee)

    # this failed around 8500 polygons due to the db connection timing out
    with open('./' + agency + '.csv', mode='w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['SiteID', 'PolygonID', 'Area', 'Density', 'MapDate'])
        for (SiteID, PolygonID, Area, Polygon) in cursor:
            polygon = json.loads(Polygon)
            geometry = convertGeoJsonToGEEGeometry(ee, polygon)
            histogram = classifyAndOutput(ee, geometry, classifier)
            mapDate = getMapDateForGeometry(ee, geometry)
            density =  histogram.get('1', 0)
            writer.writerow([SiteID, PolygonID, Area, density / 100, mapDate])

    cursor.close()
    db.close()
    file.close()


# todos:
# create a KDShrub on Controller_Polygon

# create a weighted average for a site of their shrub densities
# shrubCanopyArea = (density * area) -- per polygon
# totalArea = sum(area)
# averageDensityForSite = sum(shrubCanopyArea) / totalArea

# run csv setup on Goodyear
# SiteID, Area, Density (decimal value), PolygonID

# ------------ GEE --------------------    

def generateTraining(ee):
    groundPoints = ee.Geometry.MultiPoint(
            [[-112.3753589885482, 33.500294374765765],
             [-112.3753328370103, 33.50030388052122],
             [-112.37533686032383, 33.50027368576503],
             [-112.3754039155492, 33.500287664820114],
             [-112.3754401253709, 33.50028654649579],
             [-112.37544146647541, 33.50031730040948],
             [-112.37542202046005, 33.50036203335535],
             [-112.37532479038326, 33.5003726574266],
             [-112.37535630633919, 33.500397812825554],
             [-112.3753851400861, 33.50040564108545],
             [-112.37542101151907, 33.500434853370216],
             [-112.37533063342198, 33.50024873716163],
             [-112.37531118740662, 33.50022133819918],
             [-112.3753071640931, 33.500196735041825],
             [-112.37529643525704, 33.50017492769195],
             [-112.37518780579194, 33.500271662817426],
             [-112.37517908861264, 33.50025600627266],
             [-112.37516970088109, 33.50022972563759],
             [-112.37524914868966, 33.500151039277576],
             [-112.37530882784024, 33.500130909405726],
             [-112.37530480452672, 33.50015271676669],
             [-112.37541142233506, 33.500163900026585],
             [-112.37554160545426, 33.500256801065724],
             [-112.37544504592972, 33.50044635689771],
             [-112.37543498764592, 33.50044971186445],
             [-112.37548114861, 33.50044540764277],
             [-112.37536179030884, 33.50048119394836],
             [-112.37530948723305, 33.500475602339094],
             [-112.3752625485753, 33.5004599458312],
             [-112.37521292770852, 33.50043310609683],
             [-112.3751740356778, 33.50039843809426],
             [-112.37516062463273, 33.50037048001757],
             [-112.37556429708947, 33.50028101411145],
             [-112.37540658524249, 33.50047214309421],
             [-112.37551923802111, 33.50041958194729],
             [-112.37554538955901, 33.50039106471594],
             [-112.3755628239176, 33.50035975166677],
             [-112.37556684723113, 33.50032061033939],
             [-112.3755628239176, 33.50034353597614],
             [-112.37552124967787, 33.5004095170432],
             [-112.375497780349, 33.50043300181763],
             [-112.37546022942279, 33.50045201329704],
             [-112.37541396131728, 33.5004699064503],
             [-112.37538445701811, 33.50047605722088],
             [-112.37533818891261, 33.50048332631283],
             [-112.37529728522513, 33.500474938898996],
             [-112.37526107540343, 33.50046095987415],
             [-112.37524364104483, 33.50044977665262],
             [-112.37519670238707, 33.5004201411086],
             [-112.37516719808791, 33.50039106471594]]
    )
    shrubPoints = ee.Geometry.MultiPoint(
            [[-112.37545711587029, 33.50039211825071],
             [-112.37544906924325, 33.50039323657368],
             [-112.37541420052605, 33.5004055381253],
             [-112.37536189745026, 33.500378139212465],
             [-112.37535183916646, 33.50034738532041],
             [-112.37526064405995, 33.500392677412194],
             [-112.37524320970135, 33.50039603238101],
             [-112.3752525974329, 33.50038149418187],
             [-112.37520834098416, 33.5003848491511],
             [-112.37521705816346, 33.50037087011169],
             [-112.37520029435711, 33.50036919262682],
             [-112.37522041092473, 33.5003255780085],
             [-112.37520230601388, 33.50031383560751],
             [-112.37523011396836, 33.500225961360414],
             [-112.37522609065483, 33.50021589643381],
             [-112.37523749004315, 33.50020862731941],
             [-112.37525157164048, 33.500189615786546],
             [-112.37533472011994, 33.50016557178314],
             [-112.37534276674698, 33.5001756367156],
             [-112.37535081337403, 33.500180669181404],
             [-112.37537696491192, 33.50025727445801],
             [-112.37549590183289, 33.5001948560321],
             [-112.37548383189232, 33.5001859094275],
             [-112.37546438587697, 33.50021219007588],
             [-112.375469750295, 33.500198770171316],
             [-112.37548959238109, 33.500327861378274],
             [-112.37547081691798, 33.5003457545572],
             [-112.3754647819477, 33.50036029276237],
             [-112.37550568563518, 33.500361411085734],
             [-112.37552177888927, 33.50037091683383]]
    )

    

    return (shrubPoints, groundPoints)

def convertGeoJsonToGEEGeometry(ee, polygon):
    return ee.Geometry.Polygon(polygon['coordinates'])

def connectToGEE():
    ee.Authenticate()
    ee.Initialize(project='my-project-1525360139550')
    return ee

def generateClassifier(ee):
    (shrubPoints, groundPoints) = generateTraining(ee)
    return createClassifier(ee, shrubPoints, groundPoints)

def createMapImage(ee, featureCollection):
    return ee.ImageCollection('USDA/NAIP/DOQQ').filterBounds(featureCollection).filterDate('2023-01-01', '2024-12-31').mosaic().clip(featureCollection)

def getMapDateForGeometry(ee, geometry):
    # imagery can be from any time in the last two years
    return ee.ImageCollection('USDA/NAIP/DOQQ').filterBounds(geometry).filterDate('2023-01-01', '2025-12-31').first().date().format('YYYY-MM-d').getInfo()

def classifyAndOutput(ee, polygon, classifier):
    collection = ee.FeatureCollection(polygon)
    gMap = createMapImage(ee, collection)
    classified = gMap.classify(classifier)
    return generateHistogram(ee, classified, collection)
    

def generateHistogram(ee, image, geometry):
    # Step 1: Compute histogram of class counts
    class_counts = image.reduceRegion(
        reducer=ee.Reducer.frequencyHistogram(),
        geometry=geometry,
        scale=1,
        maxPixels=1e12
    )
    
    # Step 2: Extract histogram dictionary
    histogram = ee.Dictionary(class_counts.get('classification'))  # replace 'classification' if needed
    
    # Step 3: Compute total pixels
    total_pixels = ee.Number(histogram.values().reduce(ee.Reducer.sum()))
    
    # Step 4: Compute percentage for each class
    percentages = histogram.map(lambda k, v: ee.Number(v).divide(total_pixels).multiply(100))
    
    # Print results
    return percentages.getInfo()

# Function 1: Convert MultiPoint to FeatureCollection
def multiPointToFeatureCollection(ee, geometry, landcover):
    # Step 1: Extract coordinates list
    coords = geometry.coordinates()
    
    # Step 2: Convert each coordinate to a Point geometry
    points_list = coords.map(lambda c: ee.Geometry.Point(c))
    
    # Step 3: Create FeatureCollection with properties
    size = points_list.size()
    
    # Build list of features
    features = ee.List.sequence(0, size.subtract(1)).map(
        lambda i: ee.Feature(
            ee.Geometry(points_list.get(i)),
            {
                'system:index': ee.Number(i).format(),  # string index
                'landcover': landcover
            }
        )
    )
    
    return ee.FeatureCollection(features)


def createClassifier(ee, shrubPoints, groundPoints):
# Create labeled feature collections
    boundary = ee.FeatureCollection("projects/my-project-1525360139550/assets/mygeodata")
    shrub = multiPointToFeatureCollection(ee, shrubPoints, 1)
    ground = multiPointToFeatureCollection(ee, groundPoints, 2)

# Create base imagery (NAIP)
    dataset = createMapImage(ee, boundary)

# Merge labeled training data
    newfc = shrub.merge(ground)

# Band names (must match NAIP bands, may vary)
    bands = ['R', 'G', 'B', 'N']  # update if needed, e.g. ['R', 'G', 'B', 'NIR']
    classProperty = 'landcover'

# Sample the image using training points
    training = dataset.select(bands).sampleRegions(
        collection=newfc,
        properties=[classProperty],
        scale=.6
    )

# Train classifier (CART)
    return ee.Classifier.smileCart().train(
        features=training,
        classProperty=classProperty
    )


# Function 2: Create NAIP image from FeatureCollection
def createImageFromFeatureCollection(collection):
    return (ee.ImageCollection('USDA/NAIP/DOQQ')
            .filterBounds(collection)
            .filterDate('2022-01-01', '2024-12-31')
            .mosaic()
            .clip(collection))

def main():
    grabAllShrubsFromAgency("Goodyear")

if __name__ == "__main__":
    main()
