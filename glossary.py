# -*- coding: utf-8 -*-
"""Plain-language notes for the algorithms students actually run.

A history entry says ``native:buffer, DISTANCE=500``. That is a fact, not
teaching material. This module supplies the missing half: what the algorithm
does, why one would reach for it, and the mistake people usually make.

Every note exists in both languages. The handout asks for one language and gets
one language back; there is no mixing of Chinese body text into an English
handout. Nothing here is required for recording - a missing key simply means
the handout omits that paragraph.
"""

from . import i18n

# algo id -> {"zh": {"what", "why", "pitfall"}, "en": {...}}
ALGORITHMS = {
    "native:buffer": {
        "zh": {
            "what": "把每个要素向外（填负数则向内）扩展指定距离，生成一圈缓冲区。",
            "why": "表达影响范围、服务半径、安全距离，例如「地铁站 500 米覆盖范围」。",
            "pitfall": "距离单位跟着图层坐标系走。若图层是 EPSG:4326（度），填 500 得到的是 500 度，"
                       "结果会铺满整个地球——先重投影到投影坐标系再算。",
        },
        "en": {
            "what": "Expands every feature outward (inward for negative values) by a set distance, "
                    "producing a buffer ring around it.",
            "why": "Use it to express a catchment, a service radius or a safety margin - "
                   "'the area within 500 m of a metro station'.",
            "pitfall": "The distance unit follows the layer CRS. On an EPSG:4326 layer the unit is "
                       "degrees, so 500 covers the whole planet. Reproject to a projected CRS first.",
        },
    },
    "native:clip": {
        "zh": {
            "what": "用裁剪图层的外框去切输入图层，只保留落在框内的部分。",
            "why": "把全国数据裁成本省、本市，减少后续计算量。",
            "pitfall": "裁剪只切几何，不删字段；属性表里仍是全量记录的结构。",
        },
        "en": {
            "what": "Cuts the input layer down to the outline of a clip layer, keeping only what falls inside.",
            "why": "Trim national data to one province or city so later operations run on far fewer features.",
            "pitfall": "Clipping cuts geometry only; it does not drop attributes. The table keeps its full schema.",
        },
    },
    "native:intersection": {
        "zh": {
            "what": "求两个图层的公共部分，属性两边都保留。",
            "why": "回答「哪些地块同时落在洪水淹没区内」这类叠加问题。",
            "pitfall": "两个图层坐标系必须一致，否则 QGIS 会先做一次隐式重投影，速度极慢且容易出错。",
        },
        "en": {
            "what": "Keeps only the overlapping area of two layers, carrying attributes from both.",
            "why": "Answers overlay questions such as 'which parcels sit inside the flood zone'.",
            "pitfall": "Both layers must share a CRS. Otherwise QGIS reprojects on the fly, which is slow "
                       "and easy to get wrong.",
        },
    },
    "native:union": {
        "zh": {
            "what": "把两个图层的范围合并，重叠处切成独立要素。",
            "why": "做土地利用变化对比时，先把两期数据合成同一套空间单元。",
            "pitfall": "结果要素数会明显多于输入之和，重叠区被重复切割，别误以为数据出错。",
        },
        "en": {
            "what": "Merges the extents of two layers, slicing the overlaps into separate features.",
            "why": "Put two dates of land-use data into the same set of spatial units before comparing change.",
            "pitfall": "The feature count comes out well above the sum of the inputs because overlaps are "
                       "cut apart. That is expected, not corrupt data.",
        },
    },
    "native:difference": {
        "zh": {
            "what": "从输入图层里扣掉与叠加图层重合的部分。",
            "why": "求「建成区里除去水源保护区还剩多少」。",
            "pitfall": "顺序反了结果完全不同：A 减 B ≠ B 减 A。",
        },
        "en": {
            "what": "Removes from the input layer whatever overlaps the overlay layer.",
            "why": "Answers 'how much built-up area is left once the water protection zone is removed'.",
            "pitfall": "Order matters: A minus B is not the same as B minus A.",
        },
    },
    "native:dissolve": {
        "zh": {
            "what": "把相邻或同属性的要素合并成一个整体，边界消失。",
            "why": "按行政区或土地利用类型汇总，做面状统计前的常规一步。",
            "pitfall": "不指定融合字段就全表融成一块；想按类别融合必须显式选字段。",
        },
        "en": {
            "what": "Fuses neighbouring or same-attribute features into single shapes, dropping shared borders.",
            "why": "The usual step before area statistics when summarising by district or land-use class.",
            "pitfall": "With no dissolve field the whole table melts into one shape. To merge per class you "
                       "must name the field explicitly.",
        },
    },
    "native:fixgeometries": {
        "zh": {
            "what": "修复自相交、重复节点、环方向错误等非法几何。",
            "why": "拓扑分析、入库、发布服务前的体检步骤。",
            "pitfall": "修复不是万能：严重自相交可能被改成意料之外的形状，修完要抽查。",
        },
        "en": {
            "what": "Repairs invalid geometry: self-intersections, duplicate vertices, wrong ring orientation.",
            "why": "A check-up before topology analysis, database loading or publishing a service.",
            "pitfall": "Repair is not magic: badly self-intersecting shapes can come out reshaped in "
                       "unexpected ways, so spot-check the result.",
        },
    },
    "native:joinattributesbylocation": {
        "zh": {
            "what": "按空间位置把另一张表的属性挂过来，例如给每个点标注所在行政区。",
            "why": "没有公共字段、只能靠位置关联时的标准做法。",
            "pitfall": "一个点落在多个面里会产生多条记录（一对多），需要先决定保留哪条。",
        },
        "en": {
            "what": "Attaches attributes from another table by position - tagging each point with its district, say.",
            "why": "The standard route when two datasets share no key field and only location links them.",
            "pitfall": "A point inside several polygons produces several rows (one-to-many). Decide up front "
                       "which row to keep.",
        },
    },
    "native:extractbyexpression": {
        "zh": {
            "what": "按 SQL 风格表达式筛选要素。",
            "why": "挑出满足条件的子集，如 \"POP\" > 1000000。",
            "pitfall": "字段名含中文或空格时必须用双引号包住，否则解析失败。",
        },
        "en": {
            "what": "Selects features with a SQL-style expression.",
            "why": "Pulls out the subset you care about, e.g. \"POP\" > 1000000.",
            "pitfall": "Field names containing spaces or non-ASCII characters must be wrapped in double "
                       "quotes, or parsing fails.",
        },
    },
    "native:extractbylocation": {
        "zh": {
            "what": "按与另一图层的空间关系（相交、包含、相离）筛选。",
            "why": "「选出落在河流 1 公里内的所有排污口」这类问题。",
            "pitfall": "「包含」与「相交」在小尺度数据上结果差别很大，选错条件会漏掉边界要素。",
        },
        "en": {
            "what": "Selects features by their spatial relation to another layer: intersects, contains, disjoint.",
            "why": "Questions like 'pick every outfall within 1 km of the river'.",
            "pitfall": "Contains and intersects diverge sharply at small scales. Picking the wrong predicate "
                       "silently drops features sitting on the boundary.",
        },
    },
    "native:fieldcalculator": {
        "zh": {
            "what": "用表达式新建或更新一个字段。",
            "why": "算面积、长度、人口密度，或把两个字段拼接。",
            "pitfall": "输出字段类型选错（例如面积用整型）会静默截断小数。",
        },
        "en": {
            "what": "Creates or updates a field from an expression.",
            "why": "Compute area, length or population density, or concatenate two fields.",
            "pitfall": "A wrong output type truncates silently - storing an area as integer throws away "
                       "the decimals without a warning.",
        },
    },
    "native:reprojectlayer": {
        "zh": {
            "what": "把图层转换到另一个坐标参考系。",
            "why": "做距离、面积计算前，把地理坐标系转到投影坐标系。",
            "pitfall": "重投影是有损的：反复来回转换会累积误差，尽量只转一次。",
        },
        "en": {
            "what": "Converts a layer to a different coordinate reference system.",
            "why": "Move from a geographic CRS to a projected one before measuring distances or areas.",
            "pitfall": "Reprojection is lossy. Converting back and forth accumulates error, so convert once.",
        },
    },
    "native:centroids": {
        "zh": {
            "what": "取每个要素的几何中心点。",
            "why": "把面简化成点做标注定位、核密度或就近分析。",
            "pitfall": "凹多边形的「中心」可能落在图形外面，例如环形街区。",
        },
        "en": {
            "what": "Returns the geometric centre of each feature.",
            "why": "Reduce polygons to points for label anchoring, kernel density or nearest-neighbour work.",
            "pitfall": "For concave polygons the 'centre' can fall outside the shape - a ring-shaped block, "
                       "for instance.",
        },
    },
    "native:convexhull": {
        "zh": {
            "what": "求包裹一组要素的最小凸多边形。",
            "why": "快速看一组点的整体分布范围。",
            "pitfall": "凸包会把中间的空洞也包进去，不能当成真实覆盖范围使用。",
        },
        "en": {
            "what": "Builds the smallest convex polygon enclosing a set of features.",
            "why": "A quick look at the overall spread of a point set.",
            "pitfall": "A hull swallows interior gaps, so it is not a real coverage boundary - do not use it "
                       "as one.",
        },
    },
    "native:voronoipolygons": {
        "zh": {
            "what": "生成泰森多边形：每个多边形内的任意点，到本多边形的样点最近。",
            "why": "把点的影响范围划分成面，常用于服务区近似。",
            "pitfall": "结果强烈依赖样点密度，点在边缘时外围多边形会异常巨大。",
        },
        "en": {
            "what": "Builds Thiessen polygons: any point inside a polygon is closer to that polygon's "
                    "sample point than to any other.",
            "why": "Turns point influence into areas; a common approximation of service areas.",
            "pitfall": "Output depends heavily on sample density, and edge points get absurdly large outer "
                       "polygons.",
        },
    },
    "native:zonalstatisticsfb": {
        "zh": {
            "what": "按分区统计栅格值，输出每区的均值、最大值等。",
            "why": "算各乡镇平均高程、平均坡度。",
            "pitfall": "分区与栅格的坐标系不一致会直接报错；NoData 参与计算时均值会偏。",
        },
        "en": {
            "what": "Summarises raster values per zone and reports mean, maximum and so on for each.",
            "why": "Get mean elevation or mean slope per township.",
            "pitfall": "Mismatched CRS between zones and raster fails outright, and NoData cells bias the "
                       "mean if they slip into the calculation.",
        },
    },
    "native:slope": {
        "zh": {
            "what": "由 DEM 计算坡度。",
            "why": "坡度分级是选址、水土保持的基础图层。",
            "pitfall": "输出默认是弧度还是度取决于参数设置，直接分级会得到荒谬结果。",
        },
        "en": {
            "what": "Derives slope from a DEM.",
            "why": "Classed slope is a base layer for site selection and soil-conservation work.",
            "pitfall": "Whether the output is degrees or radians depends on the parameters. Classify it "
                       "without checking and the result is nonsense.",
        },
    },
    "native:aspect": {
        "zh": {
            "what": "计算坡向（坡面朝向）。",
            "why": "分析阳坡阴坡、日照条件。",
            "pitfall": "平地没有坡向，会被赋成 -1，制图时记得单独处理。",
        },
        "en": {
            "what": "Computes aspect - the direction a slope faces.",
            "why": "Analyse sunny versus shaded slopes and solar exposure.",
            "pitfall": "Flat ground has no aspect and gets -1. Handle those cells separately when mapping.",
        },
    },
    "native:hillshade": {
        "zh": {
            "what": "由 DEM 生成山体阴影，用于地形可视化。",
            "why": "让地形图有立体感，是最常见的底图渲染。",
            "pitfall": "光源方位角与高度角决定观感，默认值在南北半球效果不同，需要按区域调整。",
        },
        "en": {
            "what": "Generates a hillshade from a DEM for terrain visualisation.",
            "why": "Gives a relief map its three-dimensional feel; the most common basemap rendering.",
            "pitfall": "Light azimuth and altitude drive the look, and the defaults read differently in the "
                       "northern and southern hemispheres. Tune them per region.",
        },
    },
    "native:mergevectorlayers": {
        "zh": {
            "what": "把多个同结构图层拼成一个。",
            "why": "分幅数据、分年度数据合并。",
            "pitfall": "字段不一致时会丢字段或产生空值，合并前先统一结构。",
        },
        "en": {
            "what": "Stacks several layers with the same structure into one.",
            "why": "Combine sheet-split or year-by-year data.",
            "pitfall": "Mismatched fields drop columns or leave nulls. Harmonise the schema before merging.",
        },
    },
    "native:multiparttosingleparts": {
        "zh": {
            "what": "把多部件要素拆成单部件。",
            "why": "统计每个独立图斑，避免一个要素包含多块。",
            "pitfall": "拆分后要素数增加，按要素计数会和原表对不上。",
        },
        "en": {
            "what": "Splits multi-part features into single parts.",
            "why": "Count each separate patch instead of letting one record hold several.",
            "pitfall": "The feature count rises, so counts no longer match the original table.",
        },
    },
    "native:creategrid": {
        "zh": {
            "what": "生成规则网格（点/线/面）。",
            "why": "做格网采样、分区统计、地图分幅。",
            "pitfall": "网格的起点默认对齐图层范围而非整坐标，跨图幅拼接时会出现半格错位。",
        },
        "en": {
            "what": "Creates a regular grid of points, lines or polygons.",
            "why": "Grid sampling, zonal statistics, map sheet division.",
            "pitfall": "The grid origin snaps to the layer extent rather than round coordinates, so adjacent "
                       "sheets end up half a cell out of phase.",
        },
    },
    "gdal:cliprasterbymasklayer": {
        "zh": {
            "what": "按矢量边界裁剪栅格。",
            "why": "把全国 DEM 裁到研究区。",
            "pitfall": "掩膜必须是面图层；裁剪后范围外的像元默认变 NoData，不是变 0。",
        },
        "en": {
            "what": "Clips a raster to a vector boundary.",
            "why": "Cut a national DEM down to your study area.",
            "pitfall": "The mask must be a polygon layer, and cells outside it become NoData by default - "
                       "not zero.",
        },
    },
    "gdal:warpreproject": {
        "zh": {
            "what": "栅格重投影或重采样。",
            "why": "把不同来源的栅格统一到同一坐标系与分辨率。",
            "pitfall": "重采样方法选错会改变数值含义：连续量用双线性，分类量必须用最近邻。",
        },
        "en": {
            "what": "Reprojects or resamples a raster.",
            "why": "Bring rasters from different sources onto one CRS and one cell size.",
            "pitfall": "A wrong resampling method changes what the numbers mean: bilinear for continuous "
                       "data, nearest neighbour for categorical.",
        },
    },
    "gdal:polygonize": {
        "zh": {
            "what": "把栅格中相同值的连通像元转成面。",
            "why": "把分类结果（如土地利用栅格）矢量化。",
            "pitfall": "结果面数可能成千上万，逐像元成面，需要先做融合或过滤小图斑。",
        },
        "en": {
            "what": "Converts connected runs of equal raster values into polygons.",
            "why": "Vectorise a classification result, such as a land-use raster.",
            "pitfall": "The output can run to thousands of polygons, one per cell cluster. Dissolve or filter "
                       "small patches first.",
        },
    },
}

# Short parameter labels as an English QGIS shows them. Kept apart from
# PARAMETERS (which holds a sentence-long explanation) because the handout
# prints these under the Chinese label, and a full sentence there would be
# noise. Missing keys simply mean no second line.
ENGLISH_LABELS = {
    "INPUT": "Input layer",
    "OVERLAY": "Overlay layer",
    "OUTPUT": "Output",
    "DISTANCE": "Distance",
    "SEGMENTS": "Segments",
    "END_CAP_STYLE": "End cap style",
    "JOIN_STYLE": "Join style",
    "MITER_LIMIT": "Miter limit",
    "DISSOLVE": "Dissolve result",
    "SEPARATE_DISJOINT": "Keep disjoint results separate",
    "FIELD_NAME": "Field name",
    "FIELD_TYPE": "Field type",
    "FIELD_LENGTH": "Field length",
    "FORMULA": "Expression",
    "EXPRESSION": "Expression",
    "TARGET_CRS": "Target CRS",
    "SOURCE_CRS": "Source CRS",
    "CRS": "CRS",
    "EXTENT": "Extent",
    "MASK": "Mask layer",
    "NODATA": "NoData value",
    "CELL_SIZE": "Cell size",
    "Z_FACTOR": "Z factor",
    "COLUMN_PREFIX": "Output column prefix",
    "STATISTICS": "Statistics",
    "PREDICATE": "Geometric predicate",
    "METHOD": "Method",
    "TOLERANCE": "Tolerance",
    "GRID_TYPE": "Grid type",
    "TYPE": "Type",
    "LAYER": "Layer",
    "distance_units": "Distance units",
    "area_units": "Area units",
    "ellipsoid": "Ellipsoid",
}

# Short parameter labels in Chinese, i.e. our own wording for the same fields.
# Needed because the recording keeps whatever language QGIS ran in: a student
# working in an English QGIS stores "Input layer" for every field, and a Chinese
# handout built straight from that reads like an English table.
CHINESE_LABELS = {
    "INPUT": "输入图层",
    "OVERLAY": "叠加图层",
    "OUTPUT": "输出图层",
    "DISTANCE": "缓冲距离",
    "SEGMENTS": "分段数",
    "END_CAP_STYLE": "端头收口方式",
    "JOIN_STYLE": "拐角连接方式",
    "MITER_LIMIT": "尖角限制",
    "DISSOLVE": "融合结果",
    "SEPARATE_DISJOINT": "分离不相连结果",
    "FIELD_NAME": "字段名",
    "FIELD_TYPE": "字段类型",
    "FIELD_LENGTH": "字段长度",
    "FORMULA": "计算表达式",
    "EXPRESSION": "表达式",
    "TARGET_CRS": "目标坐标系",
    "SOURCE_CRS": "源坐标系",
    "CRS": "坐标系",
    "EXTENT": "处理范围",
    "MASK": "掩膜图层",
    "NODATA": "无数据值",
    "CELL_SIZE": "像元大小",
    "Z_FACTOR": "高程放大系数",
    "COLUMN_PREFIX": "输出字段前缀",
    "STATISTICS": "统计量",
    "PREDICATE": "空间关系",
    "METHOD": "匹配方法",
    "TOLERANCE": "几何容差",
    "GRID_TYPE": "网格类型",
    "TYPE": "类型",
    "LAYER": "图层",
    "distance_units": "距离单位",
    "area_units": "面积单位",
    "ellipsoid": "参考椭球",
}

# param key -> short explanation, shown under the parameter table
PARAMETERS = {
    "INPUT": ("要处理的图层；一般先在图层面板里选中它再运行",
              "The layer to process; usually select it in the legend first"),
    "OVERLAY": ("叠加/参考图层", "Overlay layer"),
    "OUTPUT": ("结果存到哪里；临时图层关掉工程就没了",
               "Where the result goes; a temporary layer is gone once the project closes"),
    "DISTANCE": ("缓冲距离，单位与图层坐标系一致",
                 "Buffer distance, in the units of the layer CRS"),
    "SEGMENTS": ("圆弧的细分段数，越大越圆滑、数据量越大",
                 "Segments per quarter circle: more looks smoother and costs more"),
    "END_CAP_STYLE": ("线端头收口方式", "How line ends are capped"),
    "JOIN_STYLE": ("拐角连接方式", "How corners are joined"),
    "MITER_LIMIT": ("尖角限制，防止锐角处出现过长的尖刺",
                    "Miter limit, to stop sharp angles growing long spikes"),
    "DISSOLVE": ("是否把所有结果融成一个要素", "Whether to dissolve everything into one feature"),
    "SEPARATE_DISJOINT": ("不相连的结果是否各自保留为独立要素",
                          "Keep unconnected parts as separate features"),
    "FIELD_NAME": ("新建或更新的字段名", "Field to create or update"),
    "FIELD_TYPE": ("字段数据类型，选错会丢精度", "Field type; the wrong one loses precision"),
    "FORMULA": ("计算表达式", "Calculation expression"),
    "EXPRESSION": ("筛选表达式，字段名含中文时需加双引号",
                   "Filter expression; quote field names containing spaces"),
    "TARGET_CRS": ("目标坐标参考系", "Target CRS"),
    "SOURCE_CRS": ("源坐标参考系", "Source CRS"),
    "CRS": ("坐标参考系", "Coordinate reference system"),
    "EXTENT": ("处理范围", "Processing extent"),
    "MASK": ("掩膜图层", "Mask layer"),
    "NODATA": ("无数据值", "NoData value"),
    "CELL_SIZE": ("输出像元大小", "Output cell size"),
    "Z_FACTOR": ("高程放大系数，用于夸张地形起伏",
                 "Vertical exaggeration factor for the relief"),
    "COLUMN_PREFIX": ("输出字段前缀", "Prefix for output columns"),
    "STATISTICS": ("要计算的统计量", "Statistics to compute"),
    "PREDICATE": ("空间关系判定条件（相交/包含/相离等）",
                  "Spatial predicate: intersects, contains, disjoint"),
    "METHOD": ("匹配方法（一对一/一对多等）", "Match method: one-to-one, one-to-many"),
    "TOLERANCE": ("几何容差，用于判断「是否算同一个点」",
                  "Geometry tolerance for deciding what counts as the same point"),
    "GRID_TYPE": ("网格类型（点/线/面）", "Grid type: point, line or polygon"),
    "TYPE": ("输出类型", "Output type"),
    "distance_units": ("距离按什么单位计算；geographic 表示按度",
                       "Units the distance is measured in; geographic means degrees"),
    "area_units": ("面积按什么单位计算", "Units the area is measured in"),
    "ellipsoid": ("距离/面积在哪个椭球上量算", "Ellipsoid the distance is measured on"),
}


# Short names in both languages. QGIS returns ``displayName()`` in whatever
# language its own interface is set to, so a Chinese handout built on an English
# QGIS would otherwise be titled "Buffer", and vice versa. Ours win.
CHINESE_NAMES = {
    "native:buffer": "缓冲区",
    "native:clip": "裁剪",
    "native:intersection": "相交",
    "native:union": "联合",
    "native:difference": "差集",
    "native:dissolve": "融合",
    "native:fixgeometries": "修复几何",
    "native:joinattributesbylocation": "按位置连接属性",
    "native:extractbyexpression": "按表达式提取",
    "native:extractbylocation": "按位置提取",
    "native:fieldcalculator": "字段计算器",
    "native:reprojectlayer": "重投影",
    "native:centroids": "质心",
    "native:convexhull": "凸包",
    "native:voronoipolygons": "泰森多边形",
    "native:zonalstatisticsfb": "分区统计",
    "native:slope": "坡度",
    "native:aspect": "坡向",
    "native:hillshade": "山体阴影",
    "native:mergevectorlayers": "合并图层",
    "native:multiparttosingleparts": "多部件转单部件",
    "native:creategrid": "创建网格",
    "gdal:cliprasterbymasklayer": "按掩膜裁剪栅格",
    "gdal:warpreproject": "栅格重投影",
    "gdal:polygonize": "栅格转面",
}

ENGLISH_NAMES = {
    "native:buffer": "Buffer",
    "native:clip": "Clip",
    "native:intersection": "Intersection",
    "native:union": "Union",
    "native:difference": "Difference",
    "native:dissolve": "Dissolve",
    "native:fixgeometries": "Fix geometries",
    "native:joinattributesbylocation": "Join attributes by location",
    "native:extractbyexpression": "Extract by expression",
    "native:extractbylocation": "Extract by location",
    "native:fieldcalculator": "Field calculator",
    "native:reprojectlayer": "Reproject layer",
    "native:centroids": "Centroids",
    "native:convexhull": "Convex hull",
    "native:voronoipolygons": "Voronoi polygons",
    "native:zonalstatisticsfb": "Zonal statistics",
    "native:slope": "Slope",
    "native:aspect": "Aspect",
    "native:hillshade": "Hillshade",
    "native:mergevectorlayers": "Merge vector layers",
    "native:multiparttosingleparts": "Multipart to single parts",
    "native:creategrid": "Create grid",
    "gdal:cliprasterbymasklayer": "Clip raster by mask layer",
    "gdal:warpreproject": "Warp (reproject)",
    "gdal:polygonize": "Polygonize",
}


def algorithm_note(alg_id):
    """Return {'what','why','pitfall'} for an algorithm, or {} when unknown."""
    entry = ALGORITHMS.get(alg_id or "")
    if not entry:
        return {}
    lang = i18n.current_language()
    return entry.get(lang) or entry.get("zh") or {}


# Enum options are stored as the option *text* QGIS produced at record time, so
# a step recorded in Chinese keeps "圆角" even when the handout is English.
# Only the two enums we can name with certainty are re-spelled; anything else
# keeps whatever QGIS said, which is better than inventing a translation.
ENUM_OPTIONS = {
    "END_CAP_STYLE": (("圆头", "平头", "方头"), ("Round", "Flat", "Square")),
    "JOIN_STYLE": (("圆角", "尖角", "斜角"), ("Round", "Miter", "Bevel")),
}


def enum_text(key, index):
    """English wording for an enum option, or '' when we do not know it."""
    pair = ENUM_OPTIONS.get(key or "")
    if not pair or not isinstance(index, int):
        return ""
    zh, en = pair
    names = en if i18n.is_english() else zh
    if 0 <= index < len(names):
        return names[index]
    return ""


def algorithm_name(alg_id, fallback=""):
    """Short algorithm name in the active language; *fallback* when unknown."""
    names = ENGLISH_NAMES if i18n.is_english() else CHINESE_NAMES
    return names.get(alg_id or "", fallback)


def bilingual_name(alg_id, fallback=""):
    """Name to print on a heading.

    Many students run QGIS with an English interface while reading a Chinese
    handout, so "缓冲区" alone is not enough to find the tool in the toolbox.
    In Chinese the English UI name rides along in brackets - "缓冲区（Buffer）";
    in English nothing is added.
    """
    zh = algorithm_name(alg_id, fallback)
    if i18n.is_english():
        return zh
    en = ENGLISH_NAMES.get(alg_id or "", "")
    if not en or not zh or en == zh:
        return zh
    if en in zh:
        return zh
    return "{}（{}）".format(zh, en)


def english_label(key):
    """The wording an English QGIS prints for a parameter; '' when unknown.

    Printed as a small second line under the Chinese label, so the reader can
    match "输入图层" to the "Input layer" row in front of them.
    """
    return ENGLISH_LABELS.get(key or "", "")


def label(key):
    """Short parameter label in the active language; '' when we have none."""
    if i18n.is_english():
        return ENGLISH_LABELS.get(key or "", "")
    return CHINESE_LABELS.get(key or "", "")


def parameter_note(key):
    """Return a one-line explanation for a parameter key, or ''."""
    entry = PARAMETERS.get(key or "")
    if not entry:
        return ""
    return entry[1] if i18n.is_english() else entry[0]


def coverage():
    """How many algorithms have teaching notes; shown in the handout footer."""
    return len(ALGORITHMS)
