# -*- coding: utf-8 -*-
"""Plain-language notes for the algorithms students actually run.

A history entry says ``native:buffer, DISTANCE=500``. That is a fact, not
teaching material. This module supplies the missing half: what the algorithm
does, why one would reach for it, and the mistake people usually make.

Nothing here is required for recording. Every lookup is optional, and a missing
key simply means the handout omits that paragraph.
"""

# algo id -> {"what", "why", "pitfall"}
ALGORITHMS = {
    "native:buffer": {
        "what": "把每个要素向外（填负数则向内）扩展指定距离，生成一圈缓冲区。",
        "why": "表达影响范围、服务半径、安全距离，例如「地铁站 500 米覆盖范围」。",
        "pitfall": "距离单位跟着图层坐标系走。若图层是 EPSG:4326（度），填 500 得到的是 500 度，"
                   "结果会铺满整个地球——先重投影到投影坐标系再算。",
    },
    "native:clip": {
        "what": "用裁剪图层的外框去切输入图层，只保留落在框内的部分。",
        "why": "把全国数据裁成本省、本市，减少后续计算量。",
        "pitfall": "裁剪只切几何，不删字段；属性表里仍是全量记录的结构。",
    },
    "native:intersection": {
        "what": "求两个图层的公共部分，属性两边都保留。",
        "why": "回答「哪些地块同时落在洪水淹没区内」这类叠加问题。",
        "pitfall": "两个图层坐标系必须一致，否则 QGIS 会先做一次隐式重投影，速度极慢且容易出错。",
    },
    "native:union": {
        "what": "把两个图层的范围合并，重叠处切成独立要素。",
        "why": "做土地利用变化对比时，先把两期数据合成同一套空间单元。",
        "pitfall": "结果要素数会明显多于输入之和，重叠区被重复切割，别误以为数据出错。",
    },
    "native:difference": {
        "what": "从输入图层里扣掉与叠加图层重合的部分。",
        "why": "求「建成区里除去水源保护区还剩多少」。",
        "pitfall": "顺序反了结果完全不同：A 减 B ≠ B 减 A。",
    },
    "native:dissolve": {
        "what": "把相邻或同属性的要素合并成一个整体，边界消失。",
        "why": "按行政区或土地利用类型汇总，做面状统计前的常规一步。",
        "pitfall": "不指定融合字段就全表融成一块；想按类别融合必须显式选字段。",
    },
    "native:fixgeometries": {
        "what": "修复自相交、重复节点、环方向错误等非法几何。",
        "why": "拓扑分析、入库、发布服务前的体检步骤。",
        "pitfall": "修复不是万能：严重自相交可能被改成意料之外的形状，修完要抽查。",
    },
    "native:joinattributesbylocation": {
        "what": "按空间位置把另一张表的属性挂过来，例如给每个点标注所在行政区。",
        "why": "没有公共字段、只能靠位置关联时的标准做法。",
        "pitfall": "一个点落在多个面里会产生多条记录（一对多），需要先决定保留哪条。",
    },
    "native:extractbyexpression": {
        "what": "按 SQL 风格表达式筛选要素。",
        "why": "挑出满足条件的子集，如 \"POP\" > 1000000。",
        "pitfall": "字段名含中文或空格时必须用双引号包住，否则解析失败。",
    },
    "native:extractbylocation": {
        "what": "按与另一图层的空间关系（相交、包含、相离）筛选。",
        "why": "「选出落在河流 1 公里内的所有排污口」这类问题。",
        "pitfall": "「包含」与「相交」在小尺度数据上结果差别很大，选错条件会漏掉边界要素。",
    },
    "native:fieldcalculator": {
        "what": "用表达式新建或更新一个字段。",
        "why": "算面积、长度、人口密度，或把两个字段拼接。",
        "pitfall": "输出字段类型选错（例如面积用整型）会静默截断小数。",
    },
    "native:reprojectlayer": {
        "what": "把图层转换到另一个坐标参考系。",
        "why": "做距离、面积计算前，把地理坐标系转到投影坐标系。",
        "pitfall": "重投影是有损的：反复来回转换会累积误差，尽量只转一次。",
    },
    "native:centroids": {
        "what": "取每个要素的几何中心点。",
        "why": "把面简化成点做标注定位、核密度或就近分析。",
        "pitfall": "凹多边形的「中心」可能落在图形外面，例如环形街区。",
    },
    "native:convexhull": {
        "what": "求包裹一组要素的最小凸多边形。",
        "why": "快速看一组点的整体分布范围。",
        "pitfall": "凸包会把中间的空洞也包进去，不能当成真实覆盖范围使用。",
    },
    "native:voronoipolygons": {
        "what": "生成泰森多边形：每个多边形内的任意点，到本多边形的样点最近。",
        "why": "把点的影响范围划分成面，常用于服务区近似。",
        "pitfall": "结果强烈依赖样点密度，点在边缘时外围多边形会异常巨大。",
    },
    "native:zonalstatisticsfb": {
        "what": "按分区统计栅格值，输出每区的均值、最大值等。",
        "why": "算各乡镇平均高程、平均坡度。",
        "pitfall": "分区与栅格的坐标系不一致会直接报错；NoData 参与计算时均值会偏。",
    },
    "native:slope": {
        "what": "由 DEM 计算坡度。",
        "why": "坡度分级是选址、水土保持的基础图层。",
        "pitfall": "输出默认是弧度还是度取决于参数设置，直接分级会得到荒谬结果。",
    },
    "native:aspect": {
        "what": "计算坡向（坡面朝向）。",
        "why": "分析阳坡阴坡、日照条件。",
        "pitfall": "平地没有坡向，会被赋成 -1，制图时记得单独处理。",
    },
    "native:hillshade": {
        "what": "由 DEM 生成山体阴影，用于地形可视化。",
        "why": "让地形图有立体感，是最常见的底图渲染。",
        "pitfall": "光源方位角与高度角决定观感，默认值在南北半球效果不同，需要按区域调整。",
    },
    "native:mergevectorlayers": {
        "what": "把多个同结构图层拼成一个。",
        "why": "分幅数据、分年度数据合并。",
        "pitfall": "字段不一致时会丢字段或产生空值，合并前先统一结构。",
    },
    "native:multiparttosingleparts": {
        "what": "把多部件要素拆成单部件。",
        "why": "统计每个独立图斑，避免一个要素包含多块。",
        "pitfall": "拆分后要素数增加，按要素计数会和原表对不上。",
    },
    "native:creategrid": {
        "what": "生成规则网格（点/线/面）。",
        "why": "做格网采样、分区统计、地图分幅。",
        "pitfall": "网格的起点默认对齐图层范围而非整坐标，跨图幅拼接时会出现半格错位。",
    },
    "gdal:cliprasterbymasklayer": {
        "what": "按矢量边界裁剪栅格。",
        "why": "把全国 DEM 裁到研究区。",
        "pitfall": "掩膜必须是面图层；裁剪后范围外的像元默认变 NoData，不是变 0。",
    },
    "gdal:warpreproject": {
        "what": "栅格重投影或重采样。",
        "why": "把不同来源的栅格统一到同一坐标系与分辨率。",
        "pitfall": "重采样方法选错会改变数值含义：连续量用双线性，分类量必须用最近邻。",
    },
    "gdal:polygonize": {
        "what": "把栅格中相同值的连通像元转成面。",
        "why": "把分类结果（如土地利用栅格）矢量化。",
        "pitfall": "结果面数可能成千上万，逐像元成面，需要先做融合或过滤小图斑。",
    },
}

# param key -> short explanation, shown under the parameter table
PARAMETERS = {
    "INPUT": "输入图层",
    "OVERLAY": "叠加/参考图层",
    "OUTPUT": "输出结果",
    "DISTANCE": "缓冲距离，单位与图层坐标系一致",
    "SEGMENTS": "圆弧的细分段数，越大越圆滑、数据量越大",
    "END_CAP_STYLE": "线端头收口方式",
    "JOIN_STYLE": "拐角连接方式",
    "MITER_LIMIT": "尖角限制，防止锐角处出现过长的尖刺",
    "DISSOLVE": "是否把所有结果融成一个要素",
    "FIELD_NAME": "新建或更新的字段名",
    "FIELD_TYPE": "字段数据类型，选错会丢精度",
    "FORMULA": "计算表达式",
    "EXPRESSION": "筛选表达式，字段名含中文时需加双引号",
    "TARGET_CRS": "目标坐标参考系",
    "SOURCE_CRS": "源坐标参考系",
    "CRS": "坐标参考系",
    "EXTENT": "处理范围",
    "MASK": "掩膜图层",
    "NODATA": "无数据值",
    "CELL_SIZE": "输出像元大小",
    "Z_FACTOR": "高程放大系数，用于夸张地形起伏",
    "COLUMN_PREFIX": "输出字段前缀",
    "STATISTICS": "要计算的统计量",
    "PREDICATE": "空间关系判定条件（相交/包含/相离等）",
    "METHOD": "匹配方法（一对一/一对多等）",
    "TOLERANCE": "几何容差，用于判断「是否算同一个点」",
    "GRID_TYPE": "网格类型（点/线/面）",
    "TYPE": "输出类型",
}


def algorithm_note(alg_id):
    """Return {'what','why','pitfall'} for an algorithm, or {} when unknown."""
    return ALGORITHMS.get(alg_id or "", {})


def parameter_note(key):
    """Return a one-line explanation for a parameter key, or ''."""
    return PARAMETERS.get(key or "", "")


def coverage():
    """How many algorithms have teaching notes; shown in the handout footer."""
    return len(ALGORITHMS)
