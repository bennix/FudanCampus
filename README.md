# 复旦大学 · 邯郸校区三维漫游

**中文** · [English](README.en.md)　|　[进入校园](https://bennix.github.io/FudanCampus/?lang=zh) · [实时电影巡游](https://bennix.github.io/FudanCampus/cinematic/?lang=zh) · [《日月之间》制作手记](https://bennix.github.io/FudanCampus/making-of/?lang=zh) · [Making the film](https://bennix.github.io/FudanCampus/making-of/?lang=en)

**[▶ 观看《纸上复旦 II · 日月之间》](https://bennix.github.io/FudanCampus/?film&lang=zh)**　·　01:08　·　35 MB

[![播放影片，红纸飞机转入燕园](web/making-of/stills/yan-gate.webp)](https://bennix.github.io/FudanCampus/?film&lang=zh)

[走进燕园](https://bennix.github.io/FudanCampus/?view=yanyuan-gate&lang=zh) · [日本研究中心](https://bennix.github.io/FudanCampus/?view=japan&lang=zh) · [木桥与荷塘](https://bennix.github.io/FudanCampus/?view=yanyuan-bridge&lang=zh)

从中轴广场到老校门，跟着红纸飞机从右往左转进燕园门洞。穿过竹影，先见日本研究中心，再到木桥与荷塘。网页漫游同步了影片的门洞、深色弧栏、太湖石、荷花和研究中心南立面。

<details>
<summary>燕园模型与步行碰撞</summary>

在 web 目录运行下列命令即可从压缩几何数据重建三档模型与步行碰撞。网页构建直接使用已生成的 GLB。

```sh
node build-fudan-world.mjs --garden-only
node build-walk-collision.mjs
npm run test:lod && npm run test:walk
```

若从本地影片工程重新提取几何，先运行下列命令。影片工程和未压缩中间文件不随网页发布。

```sh
blender -b --factory-startup --disable-autoexec film.blend --python-exit-code 1 -P ../scripts/export_yan_garden.py -- /tmp/yan-export
node pack-yan-garden.mjs /tmp/yan-export/film-meshes.bin
```

</details>

## 中英双语与影片制作

在首页、三维场景、地图、VR 面板、实时巡游和制作手记内均可切换语言。链接中的 `?lang=zh` 或 `?lang=en` 优先，其次采用本机上次的选择。首次访问时，英文浏览器使用英文，其余默认中文。已选景点、地图坐标与打卡记录使用同一套原始数据。校门匾额、实拍照片、地图原件和历史资料保留原文字。

《纸上复旦 II · 日月之间》的[制作手记](https://bennix.github.io/FudanCampus/making-of/?lang=zh)从校园地图讲到模型定位、PBR 材质、植物替换、运镜、Google Colab 渲染、混音与交付。可在四教花坛拖动对照第 949 帧，也能从剧照跳入对应的实时场景。网站提供全长网页播放版和精选剧照。影片母版、原曲和离线工程单独保存。

本地预览可在 `web/` 运行 `npm ci` 和 `npx vite --config vite.local.config.ts`。语言选择见 `web/lib/locale.ts`，界面译文和地点名见 `web/lib/copy.ts` 与 `web/lib/places.ts`。新增地点后保留原始编号与名称，补充英文显示名，再运行 `npm run test:language`。网页报告的英文导读与图版链接可从[立面调研](https://bennix.github.io/FudanCampus/elevation-research-report-en.html?lang=en)及[技术报告](https://bennix.github.io/FudanCampus/technical-report-en.html?lang=en)访问。

## 邯郸校区地图与街景

[校园地图](https://bennix.github.io/FudanCampus/?map) · [北区体育馆](https://bennix.github.io/FudanCampus/?view=gym) · [立人生物楼](https://bennix.github.io/FudanCampus/?view=liren) · [屠海鸣图书馆](https://bennix.github.io/FudanCampus/?view=tu-library) · [日月西路](https://bennix.github.io/FudanCampus/?view=riyue) · [光华大道](https://bennix.github.io/FudanCampus/?view=avenue) · [相辉堂正面](https://bennix.github.io/FudanCampus/?view=xianghui-front) · [理科图书馆](https://bennix.github.io/FudanCampus/?view=library) · [理图台阶与坡道](https://bennix.github.io/FudanCampus/?view=library-entry) · [化学楼](https://bennix.github.io/FudanCampus/?view=chemistry)

在首页选择「校园地图」，或在鸟瞰和步行模式按 M。拖动地图，用滚轮、双指或加减按钮缩放，选择建筑或点选校园内的位置即可前往。「我的位置」显示当前虚拟视角或步行位置。打卡记录保存在当前浏览器。地图与三维场景共用坐标，比例尺仅用于场景内估距。

保留原校门和照片确认过的建筑细节，补充相辉堂南立面、理科图书馆与化学楼入口、道路铺装、绿化和路灯。南侧有 128 处建筑轮廓，其中 54 处暂未核实名称。北区按 121 个宿舍编号及留学生公寓重建。北区体育馆采用斜向轮廓、两层大窗、白色竖肋和采光屋面。本部、老校园与东区的 85 处街区建筑中，64 处将开放轮廓配准到旧图地块。西区按 2025 年“复旦源”航拍补建新校史馆，保留原校史馆奕住堂（今校友馆）。燕园、老校门和日本研究中心另建实景外观。缺少实测数据的楼高、门窗、道路和植栽为近似复原。

### 校园近景

- [五教转角楼梯](https://bennix.github.io/FudanCampus/?view=teaching5-stairs)可看连续的白色栏板和半层平台题字。[六教北侧俯视](https://bennix.github.io/FudanCampus/?view=teaching6-north)可看两翼窗墙和[内院走廊](https://bennix.github.io/FudanCampus/?view=teaching6)。
- [叶耀珍学生活动中心（74）](https://bennix.github.io/FudanCampus/?view=yeyaozhen)一层是本超。从[连廊上方](https://bennix.github.io/FudanCampus/?view=yeyaozhen-rear)能看到整圆屋面和[南楼（75）](https://bennix.github.io/FudanCampus/?view=yeyaozhen-south)。校图中两座楼各有独立入口。
- [北区食堂](https://bennix.github.io/FudanCampus/?view=canteen)可切到[入口台阶](https://bennix.github.io/FudanCampus/?view=canteen-door)。[7 号仓库](https://bennix.github.io/FudanCampus/?view=warehouse)材料配色为示意，详见[建模说明](https://bennix.github.io/FudanCampus/model-credits.html#warehouse)。
- [一教与综合楼之间](https://bennix.github.io/FudanCampus/?view=teaching)的树木按绿带方向留出窗前距离。[子彬院](https://bennix.github.io/FudanCampus/?view=zibin)与光华楼共用合并贴图的读取方法，减少旋转时的材质绘制问题。

- [日晷](https://bennix.github.io/FudanCampus/?view=sundial)在本部中轴线，位于科学楼与恒隆物理楼之间。[晷面刻度](https://bennix.github.io/FudanCampus/?view=sundial-dial)和[双池俯视](https://bennix.github.io/FudanCampus/?view=sundial-pools)分别展示石刻细节与周边园路。
- [旦苑餐厅](https://bennix.github.io/FudanCampus/?view=danyuan)在本部东一门附近。可看[正门](https://bennix.github.io/FudanCampus/?view=danyuan-door)，或从高处看[光华楼与旦苑](https://bennix.github.io/FudanCampus/?view=danyuan-area)的位置。
- [新校史馆](https://bennix.github.io/FudanCampus/?view=history)与[门廊](https://bennix.github.io/FudanCampus/?view=history-door)展示灰砖、连续高窗、竖排馆名与格栅。[奕住堂](https://bennix.github.io/FudanCampus/?view=yizhu)是原校史馆，现为校友馆。[北侧正门](https://bennix.github.io/FudanCampus/?view=yizhu-door)保留空白匾额。
- [老校门](https://bennix.github.io/FudanCampus/?view=oldgate)的[匾额](https://bennix.github.io/FudanCampus/?view=oldgate-tablet)由右向左读「復旦大學」。[木门校徽](https://bennix.github.io/FudanCampus/?view=oldgate-seal)保留门缝、两圈浮雕、篆字、校名英文与年份。

### 致谢

感谢张军平教授为校园模型的完善提出许多有价值的建议。

感谢复旦大学国际关系与公共事务学院（国务学院）硕士研究生郭浩伯。项目使用 [Fudan World](https://github.com/realhansguo-ai/fudan-world) 整理的开放地图数据，参考其楼号、街景和实景校对记录，自行实现模型、材质及地图交互。地图数据 © [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)，衍生数据库按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 发布。[数据下载与完整署名](https://bennix.github.io/FudanCampus/model-credits.html#thanks)

### 实景校正

[照片和校史依据](https://bennix.github.io/FudanCampus/model-credits.html)随署名页发布。新版街区采用以下处理。

- `web/build-student-centre.mjs` 从原实拍模型提取北楼铜字、超市店面和立柱，补齐圆楼背面和南楼。屋檐及架空连廊下的步行区域保持开放。
- `web/build-north-services.mjs` 生成食堂与仓库。原始照片和 Blender 模型保留供比对。
- `web/build-fifth-stairs.mjs` 在三档模型中生成五教折返梯。楼梯、外廊开口和楼名共用 `web/lib/fifth-stairs.mjs` 的坐标。楼梯用于外观展示，尺寸和位置按[校方照片](https://bennix.github.io/FudanCampus/model-credits.html#teaching5)估算。
- `web/build-main-axis.mjs` 按实景重建 5E 旦苑餐厅、19 号科学楼及楼前的日晷。双池、步道和草坪使用平面图中的 `sundial` 和 `dining` 坐标。晷面刻线与石座铭文按照片绘制，角度和尺寸未经实测。
- `web/build-gate-seal.mjs` 分别生成老校门两扇木门的浮雕。校门和新校史馆的题字用近似字形。
- `web/build-historic.mjs` 与平面图共用燕园水岸和园路。西侧新馆 A 栋取代旧图 34、35 号地块的占位体量，49 号燕园恢复为园林。原地图仍可在“地图对照”查看。
- `web/build-library-front.mjs` 保留原理图模型的墙体、窗框和金属字，重建中央双扇门、两侧窄窗和门前平台。石阶与两条弧形坡道共用平面图中的 `libraryEntry` 轮廓，步行碰撞由模型生成。
- `web/lib/landmark-geometry.ts` 在每档模型加载时替换光华楼檐口以上的屋顶和三教雕塑球壳，网页与电影巡游共用。保留源 GLB 便于比对。

### 重新生成邯郸校区补充模型

在仓库根目录执行。需要 Node.js 22.13 以上、web 依赖及 Python 3.10 以上和 Shapely 2.1。各区地图 JSON 已随仓库提交。仅在重新提取数据时，先检出 Fudan World 的 `def48a4ff7f7b3ecd2bfad98c16e91c82d34e0b9` 版本，再运行 `python3 scripts/extract_south.py /path/to/fudan-world`。

```sh
# 从原景观文件重新生成一教与综合楼之间的树列，保留原始近景文件。
node web/build-claimed-lods.mjs
# 同步理图入口和燕园轮廓，更新楼体和屋顶投影后再按新轮廓铺路、清理树木。
python3 scripts/build_campus_plan.py
node web/build-fudan-world.mjs
node web/build-walk-collision.mjs
python3 scripts/union_walk_interiors.py
python3 scripts/build_campus_plan.py
node web/build-campus-tree-lods.mjs
node web/build-fudan-world.mjs
node web/build-walk-collision.mjs
python3 scripts/union_walk_interiors.py
npm --prefix web run test:lod
npm --prefix web run test:walk
npm --prefix web run build:pages
```

## 本地第一人称漫游

双击 **启动校园.command**，打开校门实景首页，点击「开始步行漫游」从复旦校门外出发。使用 WASD 或方向键走动、Shift 快走，拖动环视；桌面也可点击「鼠标环视」锁定指针。触屏使用方向按钮。步行面板可在校门、化学楼、恒隆物理楼、理科图书馆和光华楼之间切换，打开各站实景照片，或按方向与直线距离步行到下一站。点击「退出步行」返回鸟瞰。

本地网页在原模型上叠加三栋楼的窗台、化学楼屋面收边与门把手，尺寸依据原有立面比例推定。玻璃、砖墙、混凝土及路面按材质名称增强。首次安装依赖需在 `web` 目录运行 `npm ci`，之后可离线启动。

### 弱网加载

首页按屏幕尺寸选择校门照片，进入场景后才下载三维渲染代码。单独打开地图时暂停三维下载。进入场景优先加载目标建筑和地面，步行与电影巡游先准备首景。Pages 构建为适合压缩的远景和中景 GLB 生成 gzip 副本，浏览器不支持解压或下载失败时回退到原模型。相同内容的精度档只下载一次。远景树木和灌木按相邻位置合并下载，解压后按原模型拆分，逐份校验与原文件一致。近处楼栋依次加载远景、中景、近景模型。浏览器报告慢速网络、开启节省流量，或实际模型传输持续偏慢时，同时只下载一个模型，并暂缓超过 1 MiB 的细节层。失败的请求退避重试，已显示的模型仍可浏览。步行碰撞数据先按毫米做坐标差分再压缩，构建时逐字节验证还原结果。

## 实景校园与室外步行漫游

建筑视角支持独立网址，切换后可复制地址分享。

[进入校园](https://bennix.github.io/FudanCampus/) · [曦园](https://bennix.github.io/FudanCampus/?view=xiyuan) · [叶耀珍楼](https://bennix.github.io/FudanCampus/?view=yeyaozhen) · [第三教学楼](https://bennix.github.io/FudanCampus/?view=teaching3)

三处照片模型已并入完整校园。[三教金属球](https://bennix.github.io/FudanCampus/?view=teaching3-sphere)的银色球壳和内部铜色小球一起绕竖轴转动。近景中可以暂停，左右拖动球体调整朝向，拖动背景环视。演示转速约为每 20 秒一圈。系统启用「减少动态效果」时初始暂停。附楼外置楼梯已删除，主入口扶手沿用原模型。

[正门道闸](https://bennix.github.io/FudanCampus/?view=gate-rear)以车道路面为基准，红白闸杆轴心距路面约 1.15 米。两侧机箱同步加高，步行接近时双杆自动抬起，离开后落下。

点击「步行漫游」进入室外人眼视角：WASD／方向键移动，拖动画面调整视线，Shift 快走，Esc 或「退出步行」返回原视角；触屏可使用方向按钮。道路、草坪、广场、庭院等空旷区域均可通行，不限定路线。建筑内部封闭，建筑、树干、池岸和其他实体使用独立碰撞数据阻挡；视觉 LOD 切换不会删除碰撞。模型尺寸和碰撞轮廓均基于近似复原。

碰撞来自 `web/build-walk-collision.mjs` 导出的固定三角面，`scripts/union_walk_interiors.py` 使用 Shapely 合并建筑投影并保留开放庭院孔洞。生成资源随仓库提交，线上无需 Blender 或 Python。每次更新模型后重建碰撞，并运行 `npm --prefix web run test:walk`、`npm --prefix web run build:pages`；构建检查碰撞源版本是否过期。


## 第四教学楼（17 号）照片复原

依据用户提供的八张照片，将原三层占位楼替换为六层灰白教学楼，包含正面五层挑出阳台、入口文字与台阶、竖向分缝塔、背面四列窄窗楼梯间、红褐色墙脚，以及门前弧形花坛、错位叠书雕塑和钟面。地图 footprint 和位置保留；层高、进深、花坛尺度及未拍到的部分按比例推定，雕塑基座模糊铭文未臆造。

可编辑源：`assets/buildings/17.blend`；造型：`scripts/teaching4_geometry.py`；参考原图：`references/teaching4/`。渲染见 `output/teaching4-front.png`、`output/teaching4-rear.png` 和 `output/teaching4-sculpture.png`。网页支持 `?view=teaching4`、`?view=teaching4-books`、`?view=teaching4-rear`。

单独重建（先备份手工修改过的 17.blend）：

```sh
blender -b -t 8 --python scripts/update_teaching4.py
python3 scripts/integrate_teaching4.py
blender -b -t 8 --python scripts/build_lods.py -- buildings-17
blender -b -t 8 --python scripts/build_lods.py -- shared-02
node web/validate-teaching4.mjs
```

公共区域从原 `02.glb` 派生为 `02-teaching4.glb`，仅移除旧四教主体和 2,630 个旧细节三角面。原文件保留，专项验证逐面比对其他建筑及原二进制缓冲。

## 毛主席像（58 号）

人物已替换为 [1821427398 的「毛主席雕塑像」](https://sketchfab.com/3d-models/ef18c25e1e094cf99e2b377ad7377d05)（CC BY 4.0）。保留现有基座、铭牌和地图位置，裁去下载模型自带的小基座并统一缩放、调整石材材质。该模型源自重庆大学雕像，作为外形近似替代；网页提供模型署名链接。原文件及许可说明位于 `assets/landmarks/sources/`。

- 独立源文件：`assets/landmarks/58.blend`；造型脚本：`scripts/statue_geometry.py`。
- 网页模型：`web/public/models/shared/58.glb`，保留独立地标编号。
- 仅重做雕像与网页引用：`blender -b --python scripts/update_statue.py`。
- 将单体同步进现有完整校园工程：`blender -b output/FudanCampus.blend --python scripts/integrate_statue.py`。仅替换 58 号雕像，不重新生成其他楼栋。

结合用户提供的校园地图和照片，校正主校区、东区及北区宿舍的建筑、道路和绿化；不含沙盘台座、展厅、红色模型标记。

## 本地查看

在线地址：https://bennix.github.io/FudanCampus/ 。GitHub Pages 免费托管，推送到 `main` 后由 GitHub Actions 自动部署。在线版使用 `web` 下的 `npm run build:pages` 生成纯静态网页，复用相同的校园组件、模型与实景图片；本地启动方式保持不变。

在 Finder 中双击项目目录下的 **启动校园.command**，会自动启动后台服务并打开浏览器。已启动时会直接打开页面；默认端口被其他程序占用时会自动换用空闲端口。启动后可关闭终端窗口。

也可以手动运行：

```sh
cd /Users/zhipingxu/FudanCampus/web
npm run dev -- --host 127.0.0.1 --port 5173
```

打开 http://localhost:5173 。所有模型和前端依赖均在本地，无需外部 CDN。左键旋转、右键平移、滚轮缩放，支持校园总览、地图俯视与重点建筑近景等预设视角、建筑浮动标签、树木开关、自动环绕，以及地图／照片对照。

## 建筑标签

地图和三维场景共用 `web/public/buildings.json` 的名称和锚点。自动详略模式优先显示选中目标和附近地标。点击楼体或标签可前往，放大地图可见更多楼名。国旗坪和光华楼前草坪分别标注。旧图中 97 号宣传文化干部培训中心仅见图例，坐标待核。N、S、A 前缀为内部索引。

## 文件

- `output/FudanCampus.blend`：按区域组织的可编辑 Blender 工程。
- `output/campus_aerial.png`：鸟瞰渲染。
- `web/public/campus.glb`：网页所用三维模型。
- `references/buildings.json`：地图描摹建筑坐标、名称、近似层数和形体。
- `web/public/buildings.json`：网页浮动标签与三维锚点。
- `output/campus_plan.png`：地图方向俯视渲染。
- `output/photo-version/FudanCampus.blend`：修改前的照片版备份。
- `scripts/build_campus.py`：完整程序化建模、渲染及导出脚本。

重新生成：
```sh
/Applications/Blender.app/Contents/MacOS/Blender -b -t 8 --python scripts/build_campus.py
```

使用 Blender 4.4.3 CLI 建模与渲染，通过 Blender MCP 加载与检查场景。建筑平面按附图描摹简化，名称沿用地图标注时期；层数、屋顶和立面仍为近似推定，未使用测绘资料，不能作为精确建筑或规划依据。GLB 保留基础材质，Blender 程序纹理不在网页中完整呈现。

修改地图数据后先运行 `python3 scripts/map_data.py` 再重建模型。运行 `python3 scripts/validate_map.py` 检查建筑与标签完整对应关系。

## 逸夫建筑外观细化

- 16 号逸夫楼：依据两张实景照片，细化错落楼体、圆弧红褐色竖塔、窗带、入口雨棚及弧形附楼。
- 14 号逸夫科技楼：依据实景照片，细化高低塔楼、红砖竖塔、玻璃门厅与大挑檐附馆。
- 两栋建筑在地图中的位置与各自标签保持对应，背面未见部分仍为近似补全。
- `scripts/yifu_geometry.py`、`scripts/yifu_science_geometry.py` 保存独立造型逻辑。
- `output/yifu_detail.png`、`output/yifu_science_detail.png` 为近景渲染。

## 光华楼与理科图书馆

- [27 号光华楼塔顶](https://bennix.github.io/FudanCampus/?view=guanghua-roof)保留对称柱廊，两侧蓝色梯形玻璃顶按照片比例增高，天线位于前沿石座上。
- [56 号理科图书馆](https://bennix.github.io/FudanCampus/?view=library)南侧为连续红砖立面。按[复旦大学正面照](https://gsao.fudan.edu.cn/2d/69/c1792a11625/page.htm)及现场照片重建中央双扇门和两侧窄窗。五级石阶与左右弧形坡道均可步行到达门前平台。台阶级数、坡度、宽度及背面外观为近似复原。
- 在地图中点 56 号楼可看正面，放大后点南侧入口可看[台阶与坡道](https://bennix.github.io/FudanCampus/?view=library-entry)。选择「理图入口实拍」查看三张实景，点击图片打开原图。电影巡游第六景也可切换至步行。

## 校门实景细化

按用户照片建立红砖墙、白色平檐、砖柱、红色校名、白色花格及打开的黑色铁门；暂放置于地图 65 号正门位置。校名使用字体近似表达，并非原题字描摹。网页可切换「复旦校门」近景和校门实景对照。造型脚本：`scripts/gate_geometry.py`；渲染：`output/fudan_gate_detail.png`。

## 北区体育馆、北区食堂与仓库（3 / 5 / 7）

网页版北区体育馆采用 Fudan World 整理的开放轮廓（OSM way 296012278），在 `web/build-fudan-world.mjs` 中按地图配准重建。三档共用 `models/handan/gym-near.glb`。校门沿用原模型。食堂和仓库分别使用 `canteen-near.glb` 和 `warehouse-near.glb`，三档共用。以下流程用于维护原始 Blender 模块，重新导出后请按本页顶部步骤生成网页版。

在无 Blender 时可从仓库根目录生成／更新 GLB 与清单：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/generate_north_modules.ps1
powershell -ExecutionPolicy Bypass -File scripts/strip_modular_from_shared.ps1
```

（macOS / Linux 可用 `python3 scripts/generate_north_modules.py`。）生成后请运行 `scripts/strip_modular_from_shared.ps1`，从 `models/shared/03.glb` 去掉对应简易体块，避免与分栋模型重叠。有 Blender 4.4 时仍建议 `RENDER_VIEWS=none blender -b --python scripts/build_campus.py` 做正式导出并写入 `assets/buildings/<编号>.blend`。

## 多人协作：分栋模型

网页从 `web/public/campus-lod.json` 读取实际渲染的模型，`web/public/campus-manifest.json` 记录原模块。原八栋地标的远景网格曾因 2.5% 全局减面而缺墙、碎裂，现首屏直接复用完整单体，不再二次加载同一文件；寒冰馆保留独立验收的远景模型，240 米内加载完整单体。标签沿用原建筑编号。正门朝外仍为正南。

光华楼前庭当前使用独立交付模型。东花园采光顶前的大树依实拍重建低分叉、横向粗枝及枝梢粉白花簇，保留冠层透空；爱心雕塑完整移至蓝色椅背后，网页间距约 7.7 厘米。可用 `?view=cherry` 或 `?view=heart` 直达预览。当前可编辑源为 [春樱场景](field-review/guanghua-spring-v1/guanghua-spring-branch-led-v2.blend)，目标与保护说明见 [修正记录](field-review/guanghua-spring-v1/edit-contract.md)。

| 编号 | 建筑 | 独立造型脚本 |
|---|---|---|
| 14 | 逸夫科技楼 | `scripts/yifu_science_geometry.py` |
| 16 | 逸夫楼 | `scripts/yifu_geometry.py` |
| 20 | 恒隆物理楼 | `scripts/physics_geometry.py` |
| 27 | 光华楼 | `scripts/guanghua_geometry.py` |
| 42 | 寒冰馆（本地 v14） | `web/integrate-hanbing.mjs`，从受保护成品派生 |
| 51 | 综合办公楼 | `scripts/office_geometry.py` |
| 55 | 化学楼 | `scripts/chemistry_geometry.py` |
| 56 | 理科图书馆 | `scripts/library_geometry.py`（原模型）、`web/build-library-front.mjs`（网页入口） |
| 65 | 复旦正门 | `scripts/gate_geometry.py` |
| 3 | 北区体育馆 | `scripts/north_buildings_common.py`（规格 `north_buildings_specs.json`） |
| 5 | 北区食堂 | 同上 |
| 7 | 仓库 | 同上 |

原有八栋的可编辑文件是 `assets/buildings/<编号>.blend`，完整 GLB 是 `web/public/models/buildings/<编号>.glb`，简化模型是 `web/public/models/overview/<编号>.glb`。42 号的可编辑源保留在 `field-review/hanbing-2026-09-20/hanbing-side-swap-v14/FudanCampus-campus-hanbing-v14.blend`，该文件包含校园上下文，不可当作局部坐标单体直接运行通用导出。模型使用本地坐标，朝向已烘焙；清单中的 `position` 将其放回校园，`rotation` 为零，不要再次应用地图角度。公共地形、道路、树木和普通楼栋按区域保存在 `web/public/models/shared/`。

协作者可直接编辑并保存自己的单栋 Blender 文件，然后只导出这一栋，例如：

```sh
/Applications/Blender.app/Contents/MacOS/Blender -b assets/buildings/16.blend -t 8 --python scripts/export_modular.py -- --building 16
```

提交该栋 `.blend`、完整／简化 GLB 与清单里该编号的变化即可。清单的内容哈希用于缓存更新；GLB 二进制不做文本合并，同一栋建筑尽量指定一位负责人。标签与实景图片仍在现有网页逻辑中维护。

完整重建仅适用于尚无已完成单体的独立暂存副本：

```sh
RENDER_VIEWS=none /Applications/Blender.app/Contents/MacOS/Blender -b -t 8 --python scripts/build_campus.py
```

**当前仓库禁止全量重建覆盖已完成单体。** `build_campus.py` 在清空 Blender 场景前检查，`export_modular.py` 在写文件前检查：发现已有单体或受保护建筑即中止全量导出。不要删除保护配置或已有模型来绕过检查；确需全量重建，应使用独立暂存仓库，之后逐栋审核。非保护编号仍可用 `--building ID` 单独导出。`output/FudanCampus.blend` 是远程原组合场景；本次单栋接入不修改它。原 `campus.glb` 保留为历史兼容文件，网页不再请求它。

验证：`python3 scripts/validate_modular.py`、`node web/validate-models.mjs`，以及在 `web/` 下运行 `npx tsc --noEmit` 和 `npm run build:pages`。

## 浏览器分级显示（LOD）

桌面与移动浏览器统一使用远、中、近三档模型。全校 212 个总览资源合计 36.03 MB、1,883,075 个三角面，优先加载当前视角、道路和地面。理图三档共用约 228 KB 的模型，实景对照先加载 WebP 预览。靠近其他建筑后按距离、覆盖范围和面数预算加载细节，远离时恢复总览并释放细节几何、材质与贴图。切换边界保留 25% 缓冲区，快速跳转取消过期请求；失败保留现有模型并延迟重试。

自动适配根据粗指针和 CPU 核数选择省电档，也可手动选择省电或高画质。省电档总可见几何预算 350 万三角面、普通单体细节不超过 18 万面，独立春樱近景允许 75 万面、最多 3 个普通建筑细节和 3 个并发请求，像素比最高 1.25、30 FPS 上限、关闭阴影。桌面高画质预算 500 万面、最多 6 个普通建筑细节和 5 个并发请求，60 FPS 上限、2048 阴影。静止时不重复渲染，后台标签页暂停渲染。预算不包含升级过程中短暂共存的旧模型和解析缓冲；这不是实际手机帧率保证。

源模型更新后重建 LOD，再发布（构建前自动校验源版本与资源哈希，防止发布过期模型）：

```sh
blender -b --python scripts/build_lods.py
# 只更新雕像时：
blender -b --python scripts/build_lods.py -- shared-58
python3 scripts/validate_lods.py
cd web && npm run test:lod && npm run build:pages
```

运行时清单：`web/public/campus-lod.json`；源模型清单仍为 `campus-manifest.json`。原始精度资源保留，LOD 是可重复生成的派生资源。
### 本地寒冰馆 v14 的保护和接入

`assets/protected-buildings.json` 记录本地提交 `2cdda07` 的 11 个已验收文件及 SHA-256（二进制逐字节校验，列入 `textFiles` 的文本统一换行为 LF 后校验，兼容 Windows Git 换行转换）。原始 `.blend`、两个 GLB、独立展示入口和参考信息保持原样。构建前检查这些文件，一旦变化即报错，不能通过更新哈希来掩盖非预期覆盖。此保护针对导出与构建，不代替 Git 合并时的人工审核。

在 `web/` 下运行 `npm ci` 后，使用 `npm run integrate:hanbing` 可重复生成接入产物：

- `models/buildings/42.glb`：原模型增加逆平移父节点，二进制几何和贴图保持完全相同；清单恢复其校园位置。
- `models/overview/42.glb`：仅远景使用简化几何和材质颜色，约 3.3 MB；240 米内切换到完整贴图模型。
- `models/shared/01-hanbing-v14.glb`：从远程 `01.glb` 派生，移除旧 42 号主体、独立屋顶，以及按材质合批、没有编号的旧窗框/玻璃/台阶/屋顶细节，共 1,056 个细节三角面。其他建筑的顶点和面保留；原 `01.glb` 不变。
- `models/shared/00-hanbing-v14.glb`：从远程 `00.glb` 派生，仅用本地 v14 已修整的两段道路替换穿楼路段，并恢复入口铺地。铺地沿原范围和高度重采样为连续网格，消除折叠、重叠面，地形接触处保留 15mm 间距防止闪烁；原 `00.glb` 不变。

脚本拒绝覆盖与清单哈希不符的已有接入产物。清单最后写入；其他八栋、另外四个公共模型和本地旧独立展示页不受影响。主页面增加「寒冰馆」视角，标签高度使用新建筑的包围盒。照片未确认的几何继续沿用原 `inferred` 元数据。`web/validate-hanbing-context.mjs` 额外验证非目标几何不变、旧细节清除、道路不穿入建筑以及铺地无折叠和内部裂缝。

验证：`python3 scripts/validate_modular.py`、`python3 scripts/validate_hanbing_integration.py`、`node web/validate-models.mjs`，以及在 `web/` 下运行 `npx tsc --noEmit` 和 `npm run build:pages`。Pages 构建自动先校验原文件哈希及九栋模型。已有 `hanbing-final.ts` 在全项目类型检查中存在类型错误，需与此次主校园入口的检查结果区分；原文件未作修改。

光华楼约 149 MB 的原始分片资源保留为源文件，运行时改用独立档位（约 3.61 / 9.00 / 44.85 MB），保留材质贴图和重复植被 GPU 实例化。`build_lods.py` 会自动调用 `web/build-landscape-lods.mjs` 与 `web/pack-lods.mjs`，需先在 `web` 安装依赖。原始寒冰馆受保护文件与光华楼源资产不变。主入口类型检查使用 `web/tsconfig.campus.json`；历史独立寒冰馆入口原有类型错误不在本次修改范围。

景观 LOD 对小型硬质铺地保留原拓扑，远景使用原始低密度叶片树冠，近景对树叶按完整叶片采样而非拆散三角形，避免道路孔洞和树冠消失；远景资源以保持轮廓与连续表面为先。

建筑 LOD 禁止按统一比例塌缩减面，仅合并共面冗余面并保留法线、材质、UV 与边界。完整性优先于原 5 MB 首屏目标；模型压缩使用 16 位位置量化，道路与景观地表设置独立深度偏移以避免共面闪烁。

东花园春樱按独立资源加载（2.84 / 4.87 / 9.40 MB），近景保留原始 709,192 个花叶与枝干三角面以及原贴图。其他景观资源移除该树，避免重复树冠和深度冲突；省电档近距离同样允许完整春樱。

周边 48 组树冠独立进行距离 LOD，近景保留原始叶片；树木另有省电 16 组 / 桌面 32 组细节名额，不挤占建筑名额。取消椭球树冠替代，树干保留几何细节。

矮冬青与灌木进一步分成 15 个局部组，近景保留原始完整叶片，独立使用省电 8 组 / 桌面 16 组细节名额，避免整片景观预算导致近景绿篱稀疏。

校园其余树木的 2,690 个多面体树冠簇改为带透明叶形的多层树冠，按 48 个局部区域加载三档叶片密度；原树位与树干保留。矮冬青叶片扩大覆盖面积，中近景增加内层填充，避免稀疏透空。

[MITNC-1.0](LICENSE) · [Independent work by bennix only / 仅限 bennix 可独立授权的原创内容](LICENSING.md)

## Official distribution territory and assumption of risk

**Worldwide distribution excluding the European Economic Area (EEA).** The maintainer offers this non-commercial community release outside the EEA. The maintainer distributes this release free of charge, does not display advertisements in it, and does not collect or monetize users’ personal data in connection with its distribution. The EEA comprises the Member States of the European Union, Iceland, Liechtenstein and Norway. The maintainer does not offer official installers, system images, pre-built binaries, binary updates or support to persons located in the EEA. If you are located in the EEA, please do not download these materials from the maintainer’s official distribution channels.

**Source code and future releases.** The license accompanying each version governs that version. For any future version expressly released under separate terms excluding the EEA, persons located in the EEA must not download, clone or compile the covered source code to the extent provided by those terms and permitted by applicable law. This notice preserves rights already granted, including rights under applicable open-source and third-party licenses.

**Disclaimer and user responsibility.** To the fullest extent permitted by applicable law, the software and associated materials are provided “as is,” without warranty of any kind. Users assume the risks of their own acquisition, compilation, installation and use, and are responsible for complying with laws applicable to their conduct. Back up important data, isolate experimental workflows and verify automated output. To the fullest extent permitted by law, the maintainer disclaims liability for loss of data, damage to systems or other loss arising from such use. Mandatory statutory rights and liability that cannot lawfully be excluded remain unaffected.
