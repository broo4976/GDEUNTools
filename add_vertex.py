"""
add_vertex.py
Author:       Brooke Reams (breams@esri.com)
Date:         Dec. 16, 2024
Description:  Creates a vertex on each line where
              line is intersected by a point.

Updates:


Versions:
ArcGIS Pro 3.4.3
Python 3.11.10

"""

import arcpy

# Overwrite existing output
arcpy.env.overwriteOutput = 1


def log_it(message: str, msg_type=0):
    print(message)
    if msg_type == 0:
        arcpy.AddMessage(message)
    elif msg_type == 1:
        arcpy.AddWarning(message)


def create_selection_layer(catalog_path: str, oid_set: set | list):
    select_layer = arcpy.management.MakeFeatureLayer(catalog_path)[0]
    select_layer.setSelectionSet(sorted(oid_set), method="NEW")
    
    return select_layer


# Get params
pnt_lyr = arcpy.GetParameter(0)
pnt_sql_exp = arcpy.GetParameterAsText(1)
line_lyr = arcpy.GetParameter(2)
line_sql_exp = arcpy.GetParameterAsText(3)

# Get path to database for lines layer
wrkspc = line_lyr.connectionProperties["connection_info"]["database"]
# Get catalog path for lines layer
catalog_path = arcpy.Describe(line_lyr).featureClass.catalogPath

# Apply sql expression to points
arcpy.management.SelectLayerByAttribute(pnt_lyr, "SUBSET_SELECTION", pnt_sql_exp)

# Apply sql expression to lines
arcpy.management.SelectLayerByAttribute(line_lyr, "SUBSET_SELECTION", line_sql_exp)

# Get only line that have points intersecting them
arcpy.management.SelectLayerByLocation(
    line_lyr, "INTERSECT", pnt_lyr, selection_type="SUBSET_SELECTION"
)

# Split lines at points
log_it("Split lines at points")
temp_split = "in_memory\\temp_split"
arcpy.management.SplitLineAtPoint(line_lyr, pnt_lyr, temp_split, "1 Feet")

# Unsplit lines
log_it("Unsplit lines")
temp_unsplit = "in_memory\\temp_unsplit"
arcpy.management.UnsplitLine(temp_split, temp_unsplit, "ORIG_FID")

# Create lookup dicionary of objectids and geometries to update
unsplit_dict = {}
with arcpy.da.SearchCursor(temp_unsplit, ["ORIG_FID", "SHAPE@"]) as cur:
    for row in cur:
        unsplit_dict[row[0]] = row[1]


# Get list of object ids to update in lines layer
oid_list = list(unsplit_dict.keys())

# Get selection set in layer to use in update cursor
update_lyr = create_selection_layer(catalog_path, oid_list)

# Start edit session
edit = arcpy.da.Editor(wrkspc)
edit.startEditing(with_undo=True, multiuser_mode=True)
edit.startOperation()

# Get line count
line_count = int(arcpy.management.GetCount(update_lyr).getOutput(0))
log_it(f"Line count: {line_count}")

# Update geometries in lines layer
progress_count = 0
total_count = 0
with arcpy.da.UpdateCursor(update_lyr, ["OID@", "SHAPE@"], sql_clause=(None, "ORDER BY OBJECTID ASC")) as cur:
    for row in cur:
        try:
            row[1] = unsplit_dict[row[0]]
            cur.updateRow(row)
            progress_count+=1
            total_count+=1
            if progress_count == 500:
                log_it(f"Processed {total_count} records")
                progress_count = 0
        except Exception as ex:
            log_it(f"Error processing OBJECTID: {row[0]}", 1)
            log_it(f"Shape length: {row[1].length}", 1)
            log_it(ex.args[0], 1)
    log_it(f"Processed {total_count} records")

# Stop the edit operation.
edit.stopOperation()
# Stop the edit session and save the changes
edit.stopEditing(save_changes=True)


# Clear layer selections
arcpy.management.SelectLayerByAttribute(pnt_lyr, "CLEAR_SELECTION")
arcpy.management.SelectLayerByAttribute(line_lyr, "CLEAR_SELECTION")
