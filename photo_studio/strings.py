# 界面翻译表。每行：英文|简体中文|繁體中文|日本語|한국어|Deutsch|Français|Español（留空 = 用英文）。
# 带尺寸的器材名（如 “Softbox 60×90”）只翻前面的词，见 i18n.T。品牌型号不翻译。
_ROWS = """
Studio|摄影棚|攝影棚|スタジオ|스튜디오|Studio|Studio|Estudio
Photo Studio|摄影棚|攝影棚|フォトスタジオ|포토 스튜디오|Fotostudio|Studio photo|Estudio fotográfico
Lights|灯光|燈光|ライト|조명|Licht|Lumières|Luces
Camera|相机|相機|カメラ|카메라|Kamera|Appareil|Cámara
Light|灯|燈|ライト|조명|Leuchte|Lumière|Luz
Shaper|遮挡/反光|遮擋/反光|シェイパー|셰이퍼|Lichtformer|Accessoire|Accesorio
Preset|布光预设|佈光預設|プリセット|프리셋|Vorgabe|Préréglage|Ajuste
Modifier|附件|配件|アクセサリー|액세서리|Lichtformer|Modeleur|Modificador
Grid|蜂巢|蜂巢|グリッド|그리드|Wabe|Grille|Rejilla
Honeycomb grid: narrows the beam|蜂巢：收窄光束|蜂巢：收窄光束|ハニカムグリッド：光を絞る|허니콤 그리드: 빛을 좁힘|Wabe: engt den Lichtkegel ein|Nid d'abeille : resserre le faisceau|Panal: estrecha el haz
Horizontal|横放|橫放|横向き|가로|Quer|Horizontal|Horizontal
Power|功率|功率|出力|출력|Leistung|Puissance|Potencia
10 = full power, each 1.0 is one stop|10 = 满功率，每 1.0 是一档|10 = 全功率，每 1.0 為一級|10 = フル発光、1.0 ごとに 1 段|10 = 최대 출력, 1.0마다 1스톱|10 = volle Leistung, 1,0 = eine Blende|10 = pleine puissance, 1,0 = un diaph|10 = potencia máxima, 1,0 = un paso
Meter f/|测光 f/|測光 f/|測光 f/|노출계 f/|Messung f/|Mesure f/|Medición f/
Flash meter reading at the subject. Type an aperture to set the power|主体处的测光值。直接输入光圈，自动换算功率|主體處的測光值。直接輸入光圈，自動換算功率|被写体位置の測光値。絞り値を入力すると出力を自動設定|피사체 위치의 측정값. 조리개를 입력하면 출력이 맞춰집니다|Blitzmessung am Motiv. Blende eingeben, um die Leistung zu setzen|Mesure flash au sujet. Saisir une ouverture pour régler la puissance|Lectura del flashímetro en el sujeto. Escribe una abertura para ajustar la potencia
Kelvin|色温|色溫|色温度|색온도|Farbtemperatur|Température|Temperatura
Gel|色片|色片|カラーフィルター|젤 필터|Farbfolie|Gélatine|Gel
Gel Color|色片颜色|色片顏色|フィルター色|젤 색상|Folienfarbe|Couleur du gel|Color del gel
Beam Angle|光束角|光束角|照射角|조사각|Abstrahlwinkel|Angle du faisceau|Ángulo del haz
Gobo|图案片|圖案片|ゴボ|고보|Gobo|Gobo|Gobo
Rotate|旋转|旋轉|回転|회전|Drehen|Rotation|Girar
Defocus|虚化|虛化|ぼかし|흐림|Unschärfe|Flou|Desenfoque
On|开|開|オン|켜기|An|Allumé|Encendida
Type|类型|類型|種類|종류|Typ|Type|Tipo
Height|高度|高度|高さ|높이|Höhe|Hauteur|Altura
Angle|方位|方位|角度|각도|Winkel|Angle|Ángulo
Around the subject. 0° = camera side, negative = camera left|绕主体的角度。0° = 相机方向，负数 = 相机左侧|繞主體的角度。0° = 相機方向，負數 = 相機左側|被写体まわりの角度。0° = カメラ側、マイナス = カメラ左|피사체 주위 각도. 0° = 카메라 쪽, 음수 = 카메라 왼쪽|Um das Motiv. 0° = Kameraseite, negativ = links der Kamera|Autour du sujet. 0° = côté appareil, négatif = à gauche|Alrededor del sujeto. 0° = lado de la cámara, negativo = izquierda
Distance|距离|距離|距離|거리|Abstand|Distance|Distancia
Aim at Subject|对准主体|對準主體|被写体に向ける|피사체 조준|Auf Motiv richten|Viser le sujet|Apuntar al sujeto
Tilt|俯仰|俯仰|チルト|틸트|Neigen|Inclinaison|Inclinación
Pan|水平转向|水平轉向|パン|팬|Schwenken|Panoramique|Giro
Body|机身|機身|ボディ|바디|Gehäuse|Boîtier|Cuerpo
Lens|镜头|鏡頭|レンズ|렌즈|Objektiv|Objectif|Objetivo
Focal Length|焦距|焦距|焦点距離|초점 거리|Brennweite|Focale|Focal
Aperture f/|光圈 f/|光圈 f/|絞り f/|조리개 f/|Blende f/|Ouverture f/|Abertura f/
Shutter 1/|快门 1/|快門 1/|シャッター 1/|셔터 1/|Zeit 1/|Vitesse 1/|Obturación 1/
Only affects continuous lights|只影响常亮灯|只影響持續光|定常光のみに影響|지속광에만 영향|Wirkt nur auf Dauerlicht|N'affecte que la lumière continue|Solo afecta a la luz continua
White Balance|白平衡|白平衡|ホワイトバランス|화이트 밸런스|Weißabgleich|Balance des blancs|Balance de blancos
Vertical|竖拍|直拍|縦位置|세로|Hochformat|Vertical|Vertical
Backdrop|背景|背景|背景|배경|Hintergrund|Fond|Fondo
Width|宽度|寬度|幅|폭|Breite|Largeur|Ancho
Color|颜色|顏色|色|색상|Farbe|Couleur|Color
Canvas|油画布|油畫布|キャンバス|캔버스|Leinwand|Toile|Lienzo
Ambient|环境光|環境光|環境光|주변광|Umgebungslicht|Ambiance|Ambiente
0 = blacked-out studio: only your lights|0 = 全黑影棚，只有你加的灯|0 = 全黑攝影棚，只有你加的燈|0 = 暗室スタジオ：自分のライトだけ|0 = 암실 스튜디오: 내 조명만|0 = abgedunkeltes Studio: nur deine Lichter|0 = studio noir : seulement vos lumières|0 = estudio a oscuras: solo tus luces
Add Light|添加灯|新增燈|ライトを追加|조명 추가|Leuchte hinzufügen|Ajouter une lumière|Añadir luz
Add a light on a stand, aimed at the subject|添加一盏带灯架的灯，自动对准主体|新增一盞帶燈架的燈，自動對準主體|スタンド付きライトを追加し被写体に向ける|스탠드 조명을 추가하고 피사체를 향하게 합니다|Leuchte auf Stativ hinzufügen, aufs Motiv gerichtet|Ajouter une lumière sur pied, dirigée vers le sujet|Añadir una luz con pie, apuntando al sujeto
Add Shaper|添加遮挡/反光|新增遮擋/反光|シェイパーを追加|셰이퍼 추가|Lichtformer hinzufügen|Ajouter un accessoire|Añadir accesorio
Flags, reflectors, scrims, curtains and blinds|旗板、反光板、柔光屏、纱帘、百叶窗|旗板、反光板、柔光屏、紗簾、百葉窗|フラッグ、レフ板、スクリム、カーテン、ブラインド|플래그, 반사판, 스크림, 커튼, 블라인드|Abschatter, Reflektoren, Diffusoren, Vorhänge, Jalousien|Drapeaux, réflecteurs, diffuseurs, rideaux et stores|Banderas, reflectores, difusores, cortinas y persianas
Add Camera|添加相机|新增相機|カメラを追加|카메라 추가|Kamera hinzufügen|Ajouter un appareil|Añadir cámara
Add Backdrop|添加背景|新增背景|背景を追加|배경 추가|Hintergrund hinzufügen|Ajouter un fond|Añadir fondo
Mannequin|参考模特|參考模特|マネキン|마네킹|Modell|Mannequin|Maniquí
Add a stand-in model to light|添加一个用来试光的参考模特|新增一個用來試光的參考模特|ライティング用の代役モデルを追加|조명 테스트용 모델 추가|Platzhalter-Modell zum Ausleuchten|Ajouter un modèle de substitution|Añadir un modelo de prueba
Head|头像|頭像|頭部|머리|Kopf|Tête|Cabeza
Lighting Preset|布光预设|佈光預設|ライティングプリセット|조명 프리셋|Lichtaufbau|Schéma d'éclairage|Esquema de luz
Replace the lights with a classic setup|用经典布光替换现有的灯|用經典佈光取代現有的燈|ライトを定番セットアップに置き換え|조명을 대표적인 셋업으로 교체|Lichter durch einen klassischen Aufbau ersetzen|Remplacer les lumières par un schéma classique|Sustituir las luces por un esquema clásico
Selection to Stage|所选物体上台|所選物件上台|選択物をステージへ|선택 항목을 무대로|Auswahl auf die Bühne|Sélection sur le plateau|Selección al plató
Put the selected objects on the stage floor and aim every light and the camera at them|把选中的物体放到台中央、落地，并让所有灯和相机对准它|把選取的物件放到台中央、落地，並讓所有燈和相機對準它|選択物を中央の床に置き、ライトとカメラを向ける|선택한 물체를 무대 중앙 바닥에 놓고 조명과 카메라를 향하게 합니다|Auswahl mittig auf den Boden stellen, Licht und Kamera darauf richten|Poser la sélection au centre du plateau et diriger lumières et appareil dessus|Colocar la selección en el centro del plató y apuntar luces y cámara
Move to Center|移到台中央|移到台中央|中央へ移動|중앙으로 이동|Zur Mitte bewegen|Déplacer au centre|Mover al centro
Import Model|导入模型|匯入模型|モデルを読み込む|모델 가져오기|Modell importieren|Importer un modèle|Importar modelo
Bring a model from another .blend, OBJ, FBX, glTF, STL or USD file onto the stage|把别的 .blend 工程或 OBJ、FBX、glTF、STL、USD 模型搬进棚|把別的 .blend 專案或 OBJ、FBX、glTF、STL、USD 模型搬進棚|別の .blend や OBJ / FBX / glTF / STL / USD のモデルをステージへ|다른 .blend 또는 OBJ, FBX, glTF, STL, USD 모델을 무대로 가져옵니다|Modell aus .blend, OBJ, FBX, glTF, STL oder USD auf die Bühne holen|Amener un modèle depuis un .blend, OBJ, FBX, glTF, STL ou USD|Traer un modelo desde .blend, OBJ, FBX, glTF, STL o USD
Nothing to import from this file|这个文件里没有可导入的模型|這個檔案裡沒有可匯入的模型|このファイルに読み込めるモデルがありません|이 파일에 가져올 모델이 없습니다|Nichts zu importieren|Rien à importer dans ce fichier|Nada que importar
Asset Library|素材库|素材庫|アセットライブラリ|에셋 라이브러리|Asset-Bibliothek|Bibliothèque|Biblioteca
Open the Asset Browser below: drag models from your libraries into the studio|在下方打开素材浏览器，把模型库里的模型直接拖进棚|在下方打開素材瀏覽器，把模型庫裡的模型直接拖進棚|下にアセットブラウザを開き、モデルをスタジオへドラッグ|아래에 에셋 브라우저를 열어 모델을 스튜디오로 드래그|Asset-Browser unten öffnen und Modelle ins Studio ziehen|Ouvrir le navigateur d'assets et glisser des modèles dans le studio|Abrir el explorador de recursos y arrastrar modelos al estudio
Select your product or model first|先选中你的产品或模型|先選取你的產品或模型|先に製品やモデルを選択|먼저 제품이나 모델을 선택하세요|Zuerst Produkt oder Modell auswählen|Sélectionnez d'abord votre produit|Selecciona primero tu producto
Select|选中|選取|選択|선택|Auswählen|Sélectionner|Seleccionar
Remove|删除|刪除|削除|삭제|Entfernen|Supprimer|Eliminar
Solo|单独亮|單獨亮|ソロ|솔로|Solo|Solo|Solo
Only this light on. Click again to turn all back on|只亮这一盏；再点一次全部恢复|只亮這一盞；再點一次全部恢復|このライトのみ点灯。もう一度で全点灯|이 조명만 켭니다. 다시 누르면 전부 켜집니다|Nur dieses Licht an. Erneut klicken: alle an|Cette lumière seule. Recliquer pour tout rallumer|Solo esta luz. Otro clic las enciende todas
Adjust|调节|調節|調整|조절|Anpassen|Ajuster|Ajustar
Take Photo|拍摄|拍攝|撮影|촬영|Aufnahme|Prendre la photo|Disparar
Final render through the camera|按相机出最终渲染|依相機輸出最終算圖|カメラで最終レンダリング|카메라로 최종 렌더|Finales Rendering durch die Kamera|Rendu final depuis l'appareil|Render final desde la cámara
Studio View|布光视图|佈光視圖|スタジオビュー|스튜디오 보기|Studioansicht|Vue studio|Vista de estudio
Left: studio overview. Right: live camera preview (Cycles)|左边看影棚全景，右边是相机实时预览|左邊看攝影棚全景，右邊是相機即時預覽|左：スタジオ全体、右：カメラのライブプレビュー|왼쪽: 스튜디오 전경, 오른쪽: 카메라 실시간 미리보기|Links: Studioübersicht. Rechts: Live-Vorschau der Kamera|Gauche : vue d'ensemble. Droite : aperçu en direct|Izquierda: vista general. Derecha: vista previa en vivo
Demo Studio|演示影棚|示範攝影棚|デモスタジオ|데모 스튜디오|Demo-Studio|Studio de démo|Estudio de demostración
Build a complete studio: backdrop, mannequin, camera and three-point lighting|一键搭好：背景、模特、相机和三点布光|一鍵搭好：背景、模特、相機和三點佈光|背景・モデル・カメラ・三点照明を一括作成|배경, 모델, 카메라, 3점 조명을 한 번에 구성|Komplettes Studio: Hintergrund, Modell, Kamera, Dreipunktlicht|Studio complet : fond, modèle, appareil, trois points|Estudio completo: fondo, modelo, cámara y tres puntos
Position|摆位|擺位|配置|위치|Position|Position|Posición
Subject|主体|主體|被写体|피사체|Motiv|Sujet|Sujeto
Add a light or pick a preset|加一盏灯，或选一个布光预设|加一盞燈，或選一個佈光預設|ライトを追加するかプリセットを選択|조명을 추가하거나 프리셋을 고르세요|Leuchte hinzufügen oder Vorgabe wählen|Ajoutez une lumière ou un préréglage|Añade una luz o elige un ajuste
Subject Target|主体瞄准点|主體瞄準點|被写体ターゲット|피사체 타깃|Motiv-Ziel|Cible du sujet|Objetivo del sujeto
Studio World|影棚环境|攝影棚環境|スタジオ環境|스튜디오 환경|Studio-Welt|Environnement studio|Entorno de estudio
Stand|灯架|燈架|スタンド|스탠드|Stativ|Pied|Pie
Light Stand|普通灯架|一般燈架|ライトスタンド|라이트 스탠드|Lampenstativ|Pied lumière|Pie de luz
C-Stand + Boom|C 架 + 横臂|C 架 + 橫臂|Cスタンド＋ブーム|C스탠드 + 붐|C-Stand + Ausleger|C-stand + perche|C-stand + jirafa
Hidden|隐藏灯架|隱藏燈架|非表示|숨김|Versteckt|Masqué|Oculto
Boom Arm|横臂长度|橫臂長度|ブーム長|붐 길이|Ausleger|Perche|Jirafa
Reach of the boom arm toward the subject|横臂朝主体伸出去多长|橫臂朝主體伸出去多長|被写体方向へのブームの長さ|피사체 쪽으로 뻗는 붐 길이|Reichweite des Auslegers zum Motiv|Portée de la perche vers le sujet|Alcance de la jirafa hacia el sujeto
Environment|环境|環境|環境|환경|Umgebung|Environnement|Entorno
Dark|全黑|全黑|暗室|암실|Dunkel|Noir|Oscuro
Blacked-out Studio|全黑影棚|全黑攝影棚|暗室スタジオ|암실 스튜디오|Abgedunkeltes Studio|Studio noir|Estudio a oscuras
Daylight|日光|日光|デイライト|주광|Tageslicht|Lumière du jour|Luz de día
Sun and Sky|太阳和天空|太陽和天空|太陽と空|태양과 하늘|Sonne und Himmel|Soleil et ciel|Sol y cielo
HDRI Image|HDRI 环境图|HDRI 環境圖|HDRI 画像|HDRI 이미지|HDRI-Bild|Image HDRI|Imagen HDRI
Sun Height|太阳高度|太陽高度|太陽高度|태양 고도|Sonnenhöhe|Hauteur du soleil|Altura del sol
Brightness|亮度|亮度|明るさ|밝기|Helligkeit|Luminosité|Brillo
In stops|单位：档|單位：級|段数|스톱 단위|In Blendenstufen|En diaphs|En pasos
Haze|烟雾|煙霧|ヘイズ|헤이즈|Dunst|Brume|Neblina
Fog in the air: shows light beams. Slower to render|空气里的雾：能看到光柱，渲染会变慢|空氣裡的霧：能看到光柱，算圖會變慢|空気中の霧：光芒が見える。レンダリングは遅くなる|공기 중 안개: 빛줄기가 보입니다. 렌더가 느려집니다|Nebel in der Luft: zeigt Lichtstrahlen. Rendert langsamer|Brume : révèle les faisceaux. Rendu plus lent|Niebla: muestra los haces. Render más lento
False Color|伪色曝光|偽色曝光|フォルスカラー|폴스 컬러|Falschfarben|Fausses couleurs|Falso color
Exposure check: grey = mid tone, red = clipped|曝光检查：灰 = 中间调，红 = 过曝|曝光檢查：灰 = 中間調，紅 = 過曝|露出確認：グレー = 中間調、赤 = 白飛び|노출 확인: 회색 = 중간톤, 빨강 = 클리핑|Belichtungskontrolle: Grau = Mitteltöne, Rot = überbelichtet|Contrôle d'exposition : gris = tons moyens, rouge = écrêté|Control de exposición: gris = medios, rojo = quemado
Set Plan|灯位图|燈位圖|セットプラン|세트 플랜|Lichtplan|Plan d'éclairage|Plano de luces
Export a PDF lighting diagram with camera settings and gear list, and open it|导出 PDF 灯位图：俯视布光图、相机参数、器材清单|匯出 PDF 燈位圖：俯視佈光圖、相機參數、器材清單|ライティング図・カメラ設定・機材リストを PDF で書き出して開く|조명 배치도, 카메라 설정, 장비 목록을 PDF로 내보냅니다|Lichtplan mit Kameraeinstellungen und Geräteliste als PDF exportieren|Exporter le plan d'éclairage en PDF avec réglages et matériel|Exportar el plano de luces en PDF con ajustes y equipo
Top View|俯视图|俯視圖|上面図|평면도|Draufsicht|Vue de dessus|Vista superior
Gear List|器材清单|器材清單|機材リスト|장비 목록|Geräteliste|Liste du matériel|Lista de equipo
Photo|样片|樣片|写真|사진|Foto|Photo|Foto
Exposure|曝光|曝光|露出|노출|Belichtung|Exposition|Exposición
Room|房间|房間|部屋|방|Raum|Pièce|Sala
Room with Window|带窗的房间|帶窗的房間|窓のある部屋|창문 있는 방|Raum mit Fenster|Pièce avec fenêtre|Sala con ventana
LED Tube|LED 灯管|LED 燈管|LED チューブ|LED 튜브|LED-Röhre|Tube LED|Tubo LED
LED Panel|LED 平板灯|LED 平板燈|LED パネル|LED 패널|LED-Panel|Panneau LED|Panel LED
Guides|辅助线|輔助線|ガイド|가이드|Hilfslinien|Repères|Guías
Thirds|三分法|三分法|三分割|삼분할|Drittel|Tiers|Tercios
Golden Ratio|黄金分割|黃金分割|黄金比|황금비|Goldener Schnitt|Nombre d'or|Proporción áurea
Center|中心十字|中心十字|センター|중앙|Mitte|Centre|Centro
Diagonals|对角线|對角線|対角線|대각선|Diagonalen|Diagonales|Diagonales
Crop|裁切比例|裁切比例|クロップ|크롭|Beschnitt|Recadrage|Recorte
Framing guide for another delivery format|按另一种交付比例看构图|依另一種交付比例看構圖|別の納品比率のフレーミングガイド|다른 납품 비율의 프레이밍 가이드|Rahmen für ein anderes Ausgabeformat|Cadre pour un autre format de livraison|Encuadre para otro formato de entrega
Histogram|直方图|直方圖|ヒストグラム|히스토그램|Histogramm|Histogramme|Histograma
Takes a quick test shot and shows its histogram over the camera view|试拍一张小图，把直方图叠在相机画面上|試拍一張小圖，把直方圖疊在相機畫面上|テスト撮影してヒストグラムをカメラビューに表示|테스트 촬영 후 히스토그램을 카메라 뷰에 표시|Macht eine Testaufnahme und zeigt ihr Histogramm|Fait un essai et affiche son histogramme|Hace una toma de prueba y muestra su histograma
Test Shot|试拍|試拍|テスト撮影|테스트 촬영|Testaufnahme|Essai|Toma de prueba
Take a quick small test shot and refresh the histogram|快速试拍一张小图并刷新直方图|快速試拍一張小圖並重新整理直方圖|小さくテスト撮影してヒストグラムを更新|작게 테스트 촬영하고 히스토그램을 갱신|Schnelle Testaufnahme und Histogramm aktualisieren|Essai rapide et mise à jour de l'histogramme|Toma rápida de prueba y actualiza el histograma
Framing|构图|構圖|フレーミング|프레이밍|Bildaufbau|Cadrage|Encuadre
Camera Move|运镜|運鏡|カメラワーク|카메라 무브|Kamerafahrt|Mouvement|Movimiento
Orbit|环绕|環繞|オービット|오빗|Orbit|Orbite|Órbita
Dolly|推拉|推拉|ドリー|달리|Dolly|Travelling avant|Dolly
Truck|横移|橫移|トラック|트럭|Seitfahrt|Travelling latéral|Travelling lateral
Crane|升降|升降|クレーン|크레인|Kran|Grue|Grúa
Amount|幅度|幅度|量|양|Betrag|Amplitude|Cantidad
Orbit in degrees; dolly, truck and crane in metres. Negative dolly = push in|环绕用度数；推拉、横移、升降用米。推拉填负数 = 推近|環繞用度數；推拉、橫移、升降用公尺。推拉填負數 = 推近|オービットは度、その他はメートル。ドリーの負値 = 寄り|오빗은 도, 나머지는 미터. 달리 음수 = 푸시 인|Orbit in Grad; Dolly, Seitfahrt, Kran in Metern. Negativ = heranfahren|Orbite en degrés ; le reste en mètres. Négatif = avancer|Órbita en grados; el resto en metros. Negativo = acercar
Seconds|秒数|秒數|秒|초|Sekunden|Secondes|Segundos
Create Move|生成运镜|產生運鏡|作成|무브 생성|Fahrt erstellen|Créer|Crear
Animate the camera: orbit, dolly, truck or crane, with ease in and out|给相机做环绕、推拉、横移或升降动画，缓入缓出|給相機做環繞、推拉、橫移或升降動畫，緩入緩出|カメラにオービット・ドリー・トラック・クレーンの動きを付ける|카메라에 오빗, 달리, 트럭, 크레인 애니메이션을 만듭니다|Kamera animieren: Orbit, Dolly, Seitfahrt oder Kran|Animer l'appareil : orbite, travelling ou grue|Animar la cámara: órbita, dolly, travelling o grúa
Clear Move|清除运镜|清除運鏡|クリア|무브 지우기|Fahrt löschen|Effacer|Borrar
Render Video|渲染视频|算圖影片|動画をレンダリング|비디오 렌더|Video rendern|Rendre la vidéo|Renderizar vídeo
Render the camera move as an MP4 next to the .blend file|把运镜渲染成 MP4，存在 .blend 旁边|把運鏡算成 MP4，存在 .blend 旁邊|カメラワークを .blend の隣に MP4 で書き出す|카메라 무브를 .blend 옆에 MP4로 렌더|Kamerafahrt als MP4 neben der .blend-Datei rendern|Rendre le mouvement en MP4 à côté du .blend|Renderizar el movimiento como MP4 junto al .blend
On / Off|开 / 关|開 / 關|オン / オフ|켜기 / 끄기|An / Aus|Marche / Arrêt|Encender / Apagar
Pose|姿势|姿勢|ポーズ|포즈|Pose|Pose|Pose
Turn|转身|轉身|向き|회전|Drehen|Tourner|Girar
A-Pose|A 字站姿|A 字站姿|Aポーズ|A 포즈|A-Pose|Pose en A|Pose en A
Relaxed|自然站立|自然站立|自然体|편안히 서기|Entspannt|Détendu|Relajado
Hand on Hip|单手叉腰|單手叉腰|片手を腰に|한 손 허리|Hand an der Hüfte|Main sur la hanche|Mano en la cadera
Hands on Hips|双手叉腰|雙手叉腰|両手を腰に|양손 허리|Hände an den Hüften|Mains sur les hanches|Manos en las caderas
Arms Crossed|抱臂|抱臂|腕組み|팔짱|Arme verschränkt|Bras croisés|Brazos cruzados
Hands in Pockets|手插口袋|手插口袋|ポケットに手|주머니에 손|Hände in den Taschen|Mains dans les poches|Manos en los bolsillos
Hand to Hair|手抚头发|手撫頭髮|髪に手|머리에 손|Hand im Haar|Main dans les cheveux|Mano en el pelo
Thinking|托腮思考|托腮思考|考えるポーズ|생각하는 포즈|Nachdenklich|Pensif|Pensativo
Walking|行走|行走|歩き|걷기|Gehend|Marche|Caminando
Sitting on Stool|坐在凳子上|坐在凳子上|スツールに座る|스툴에 앉기|Auf Hocker sitzend|Assis sur tabouret|Sentado en taburete
Woman · Shift Dress|女 · 连衣裙|女 · 連身裙|女性 · ワンピース|여성 · 원피스|Frau · Kleid|Femme · Robe|Mujer · Vestido
Woman · Suit|女 · 西装|女 · 西裝|女性 · スーツ|여성 · 정장|Frau · Anzug|Femme · Tailleur|Mujer · Traje
Woman · Casual|女 · 休闲|女 · 休閒|女性 · カジュアル|여성 · 캐주얼|Frau · Casual|Femme · Décontracté|Mujer · Casual
Man · Suit|男 · 西装|男 · 西裝|男性 · スーツ|남성 · 정장|Mann · Anzug|Homme · Costume|Hombre · Traje
Man · Polo|男 · Polo 衫|男 · Polo 衫|男性 · ポロ|남성 · 폴로|Mann · Polo|Homme · Polo|Hombre · Polo
Man · Sweater|男 · 毛衣|男 · 毛衣|男性 · セーター|남성 · 스웨터|Mann · Pullover|Homme · Pull|Hombre · Jersey
Female Model|基础人体（女）|基礎人體（女）|素体（女性）|기본 인체(여)|Grundkörper (w)|Corps de base (F)|Cuerpo base (M)
Male Model|基础人体（男）|基礎人體（男）|素体（男性）|기본 인체(남)|Grundkörper (m)|Corps de base (H)|Cuerpo base (H)
Aperture|光圈|光圈|絞り|조리개|Blende|Ouverture|Abertura
Shutter|快门|快門|シャッター|셔터|Verschluss|Vitesse|Obturador
1/3 Stop|1/3 档|1/3 級|1/3 段|1/3 스톱|1/3 Blende|1/3 IL|1/3 paso
One third of a stop, like one click of the camera dial|1/3 档，相当于相机拨盘转一格|1/3 級，相當於相機撥盤轉一格|1/3 段（ダイヤル 1 クリック）|1/3 스톱 (다이얼 한 칸)|1/3 Blende, ein Klick am Rad|1/3 IL, un cran de molette|1/3 de paso, un clic del dial
Flash exposure does not change with shutter speed up to the sync speed 1/250. Faster = high-speed sync (HSS), about 2 stops weaker. Continuous lights and ambient follow the shutter|闪光的曝光在同步速度 1/250 以内不随快门变；再快就是高速同步（HSS），先弱约 2 档。常亮灯和环境光随快门变|閃光的曝光在同步速度 1/250 以內不隨快門變；再快就是高速同步（HSS），先弱約 2 級。持續光和環境光隨快門變|同調速度 1/250 まではストロボ露出はシャッターで変わらない。それより速いとハイスピードシンクで約 2 段暗くなる。定常光と環境光はシャッターに従う|동조 속도 1/250까지 플래시 노출은 셔터와 무관. 더 빠르면 HSS로 약 2스톱 약해짐. 지속광과 주변광은 셔터를 따름|Bis zur Synchronzeit 1/250 ändert die Verschlusszeit die Blitzbelichtung nicht. Schneller = HSS, ca. 2 Blenden schwächer. Dauerlicht und Umgebung folgen der Zeit|Jusqu'à la synchro 1/250 la vitesse ne change pas l'exposition flash. Plus rapide = HSS, environ 2 IL de moins. Lumière continue et ambiance suivent la vitesse|Hasta la sincronización 1/250 la velocidad no cambia el flash. Más rápido = HSS, unos 2 pasos menos. La luz continua y ambiente siguen la velocidad
Keep this light, board or camera pointed at the subject|让这盏灯、这块板或相机一直对准主体|讓這盞燈、這塊板或相機一直對準主體|このライト・ボード・カメラを被写体に向け続ける|이 조명·보드·카메라가 피사체를 계속 향하게|Diese Leuchte, Tafel oder Kamera auf das Motiv gerichtet halten|Garder cette lumière, ce panneau ou l'appareil vers le sujet|Mantener esta luz, panel o cámara apuntando al sujeto
Set as Subject|设为主体|設為主體|被写体に設定|피사체로 설정|Als Motiv festlegen|Définir comme sujet|Definir como sujeto
Every light, board and camera keeps pointing at this object, even when it moves|所有灯、板子和相机会一直对准这个物体，它被移动时也跟着转|所有燈、板子和相機會一直對準這個物件，它被移動時也跟著轉|すべてのライト・ボード・カメラがこの物体を向き続ける（動かしても追従）|모든 조명·보드·카메라가 이 물체를 계속 향합니다(움직여도 따라감)|Alle Lichter, Tafeln und die Kamera bleiben auf dieses Objekt gerichtet, auch wenn es bewegt wird|Toutes les lumières, panneaux et l'appareil restent dirigés vers cet objet, même s'il bouge|Todas las luces, paneles y la cámara siguen apuntando a este objeto, aunque se mueva
Inner Diffuser|内层柔光布|內層柔光布|インナー|내부 디퓨저|Innendiffusor|Diffuseur interne|Difusor interior
Outer Diffuser|外层柔光布|外層柔光布|アウター|외부 디퓨저|Außendiffusor|Diffuseur externe|Difusor exterior
Without the front diffuser the softbox has a bright hot spot in the middle: brighter and harder|去掉外层柔光布：中间出现热点，更亮、更硬|去掉外層柔光布：中間出現熱點，更亮、更硬|フロントを外すと中央にホットスポット：明るく硬い光に|앞 디퓨저를 빼면 가운데 핫스폿: 더 밝고 딱딱함|Ohne Frontdiffusor entsteht ein Hotspot: heller und härter|Sans diffuseur avant : point chaud au centre, plus fort et plus dur|Sin difusor frontal hay un punto caliente: más intenso y duro
Real Sun|真实太阳位置|真實太陽位置|実際の太陽位置|실제 태양 위치|Echter Sonnenstand|Soleil réel|Sol real
Sun position from city, date and time|按城市、日期、时间算太阳位置|依城市、日期、時間算太陽位置|都市・日付・時刻から太陽位置を計算|도시·날짜·시간으로 태양 위치 계산|Sonnenstand aus Stadt, Datum und Uhrzeit|Position du soleil selon ville, date et heure|Posición del sol por ciudad, fecha y hora
City|城市|城市|都市|도시|Stadt|Ville|Ciudad
Month|月|月|月|월|Monat|Mois|Mes
Day|日|日|日|일|Tag|Jour|Día
Time|时间|時間|時刻|시간|Uhrzeit|Heure|Hora
North|朝北方向|朝北方向|北の向き|북쪽 방향|Norden|Nord|Norte
Which way the studio faces|影棚朝向（北在哪边）|攝影棚朝向（北在哪邊）|スタジオの向き|스튜디오 방향|Ausrichtung des Studios|Orientation du studio|Orientación del estudio
Name|名称|名稱|名前|이름|Name|Nom|Nombre
Preview View|预览视角|預覽視角|プレビュー視点|미리보기 시점|Vorschauansicht|Vue d'aperçu|Vista previa
Camera: see through the studio camera. Free: orbit freely with mouse or 3D mouse, still rendering live|相机：通过棚里的相机取景。自由：用鼠标或 3D 鼠标随意转，照样实时渲染|相機：透過棚裡的相機取景。自由：用滑鼠或 3D 滑鼠隨意轉，照樣即時算圖|カメラ：スタジオのカメラで見る。フリー：マウスや 3D マウスで自由に回す（ライブレンダリングのまま）|카메라: 스튜디오 카메라로 보기. 자유: 마우스나 3D 마우스로 자유롭게(실시간 렌더 유지)|Kamera: durch die Studiokamera. Frei: mit Maus oder 3D-Maus frei drehen, weiter live gerendert|Appareil : vue de l'appareil. Libre : tourner librement à la souris ou souris 3D, rendu en direct|Cámara: ver por la cámara. Libre: girar con ratón o ratón 3D, render en vivo
Free|自由视角|自由視角|フリー|자유 시점|Frei|Libre|Libre
Setups|布光方案|佈光方案|セットアップ|셋업|Aufbauten|Schémas|Esquemas
Save Setup|保存方案|儲存方案|保存|셋업 저장|Aufbau speichern|Enregistrer|Guardar esquema
Save every light, board and the camera as a named setup, to compare or come back to|把所有灯、板子和相机存成一个方案，方便对比或回到这一版|把所有燈、板子和相機存成一個方案，方便對比或回到這一版|全ライト・ボード・カメラを名前付きで保存し、比較や復元に使う|모든 조명·보드·카메라를 이름 붙여 저장(비교·복원용)|Alle Lichter, Tafeln und die Kamera als Aufbau speichern|Enregistrer lumières, panneaux et appareil pour comparer|Guardar luces, paneles y cámara para comparar
Load Setup|切换到此方案|切換到此方案|読み込む|셋업 불러오기|Aufbau laden|Charger|Cargar esquema
Delete Setup|删除方案|刪除方案|削除|셋업 삭제|Aufbau löschen|Supprimer|Eliminar esquema
Duplicate|复制一个|複製一個|複製|복제|Duplizieren|Dupliquer|Duplicar
Another one of the same, placed a little to the side|复制一个一模一样的，放在旁边|複製一個一模一樣的，放在旁邊|同じものを横に複製|같은 것을 옆에 복제|Gleiches Gerät daneben|Un identique, un peu à côté|Otro igual, al lado
Ratio|光比|光比|ライティング比|조명비|Lichtverhältnis|Rapport|Relación
stops|档|級|段|스톱|Blenden|IL|pasos
Bulb|灯泡|燈泡|電球|전구|Glühbirne|Ampoule|Bombilla
Candle Flame|烛光|燭光|ろうそくの炎|촛불|Kerzenflamme|Flamme|Llama de vela
Ring Reflector|环形灯头|環形燈頭|リングリフレクター|링 리플렉터|Ringreflektor|Réflecteur annulaire|Reflector anular
Tungsten Bulb 60W|钨丝灯泡 60W|鎢絲燈泡 60W|白熱電球 60W|텅스텐 전구 60W|Glühbirne 60 W|Ampoule tungstène 60 W|Bombilla 60 W
Tungsten Bulb 100W|钨丝灯泡 100W|鎢絲燈泡 100W|白熱電球 100W|텅스텐 전구 100W|Glühbirne 100 W|Ampoule tungstène 100 W|Bombilla 100 W
Candle|蜡烛|蠟燭|ろうそく|양초|Kerze|Bougie|Vela
More|更多|更多|その他|더보기|Mehr|Plus|Más
Add|添加|新增|追加|추가|Hinzufügen|Ajouter|Añadir
Model|模特|模特|モデル|모델|Modell|Modèle|Modelo
Import|导入|匯入|読み込み|가져오기|Import|Importer|Importar
To Stage|上台|上台|ステージへ|무대로|Auf Bühne|Sur plateau|Al plató
Selected|选中器材|選取器材|選択中|선택됨|Auswahl|Sélection|Selección
Shaping|光形（蜂巢、柔光布、图案）|光形（蜂巢、柔光布、圖案）|配光|광 형태|Lichtformung|Mise en forme|Modelado
White Balance & Position|白平衡与机位|白平衡與機位|WB と位置|화이트밸런스·위치|Weißabgleich & Position|Balance & position|Balance y posición
Backdrop & Environment|背景与环境|背景與環境|背景と環境|배경과 환경|Hintergrund & Umgebung|Fond & environnement|Fondo y entorno
Studio Room|写实影棚房间|寫實攝影棚房間|スタジオルーム|스튜디오 룸|Studioraum|Pièce du studio|Sala de estudio
Real walls, floor and ceiling around the set|在布景周围加上真实的墙、地板和天花板|在佈景周圍加上真實的牆、地板和天花板|セットの周りに実物の壁・床・天井|세트 주위에 실제 벽·바닥·천장|Echte Wände, Boden und Decke um das Set|Murs, sol et plafond réels autour du plateau|Paredes, suelo y techo reales alrededor
Size|大小|大小|サイズ|크기|Größe|Taille|Tamaño
Small|小|小|小|소|Klein|Petit|Pequeño
Medium|中|中|中|중|Mittel|Moyen|Mediano
Large|大|大|大|대|Groß|Grand|Grande
Extra Large|超大|超大|特大|특대|Sehr groß|Très grand|Muy grande
Style|风格|風格|スタイル|스타일|Stil|Style|Estilo
White Studio|白墙棚|白牆棚|白壁スタジオ|화이트 스튜디오|Weißes Studio|Studio blanc|Estudio blanco
Industrial Loft|工业 loft|工業 loft|インダストリアル ロフト|인더스트리얼 로프트|Industrie-Loft|Loft industriel|Loft industrial
Black Studio|黑棚|黑棚|黒スタジオ|블랙 스튜디오|Schwarzes Studio|Studio noir|Estudio negro
Daylight Studio|自然光棚|自然光棚|自然光スタジオ|자연광 스튜디오|Tageslichtstudio|Studio lumière du jour|Estudio de luz natural
Ceiling|天花板|天花板|天井|천장|Decke|Plafond|Techo
Add Window|开窗|開窗|窓を追加|창문 추가|Fenster hinzufügen|Ajouter une fenêtre|Añadir ventana
Cut a window into a wall. Click it to drag its size and position|在墙上开一扇窗。点它就能拖箭头改大小和位置|在牆上開一扇窗。點它就能拖箭頭改大小和位置|壁に窓を開ける。クリックして矢印でサイズと位置を変更|벽에 창을 냅니다. 클릭해 화살표로 크기와 위치 조절|Fenster in eine Wand schneiden; anklicken, um Größe und Lage zu ziehen|Percer une fenêtre ; cliquez pour ajuster taille et position|Abrir una ventana; haz clic para ajustar tamaño y posición
Environment switched to daylight|环境已切到日光，窗外才有光|環境已切到日光，窗外才有光|環境をデイライトに切り替えました|환경을 주광으로 바꿨습니다|Umgebung auf Tageslicht gestellt|Environnement passé en lumière du jour|Entorno cambiado a luz de día
Wall|墙|牆|壁|벽|Wand|Mur|Pared
Back Wall|后墙|後牆|奥の壁|뒷벽|Rückwand|Mur du fond|Pared del fondo
Front Wall|前墙|前牆|手前の壁|앞벽|Vorderwand|Mur avant|Pared frontal
Right Wall|右墙|右牆|右の壁|오른쪽 벽|Rechte Wand|Mur droit|Pared derecha
Left Wall|左墙|左牆|左の壁|왼쪽 벽|Linke Wand|Mur gauche|Pared izquierda
Along the wall, from its middle|沿墙的位置（从墙中间算）|沿牆的位置（從牆中間算）|壁の中央からの位置|벽 중앙에서의 위치|Entlang der Wand, ab Mitte|Le long du mur, depuis le milieu|A lo largo de la pared, desde el centro
Sill Height|窗台高度|窗台高度|窓台の高さ|창턱 높이|Brüstungshöhe|Hauteur d'allège|Altura del alféizar
Panes Across|横向格数|橫向格數|横の枠数|가로 칸 수|Felder quer|Carreaux en largeur|Paneles horizontales
Panes Down|竖向格数|豎向格數|縦の枠数|세로 칸 수|Felder hoch|Carreaux en hauteur|Paneles verticales
Window|窗户|窗戶|窓|창문|Fenster|Fenêtre|Ventana
None|无|無|なし|없음|Keine|Aucun|Ninguno
No Backdrop|不用背景|不用背景|背景なし|배경 없음|Kein Hintergrund|Sans fond|Sin fondo
Texture|质感背景布|質感背景布|テクスチャ|텍스처|Textur|Texture|Textura
Textured Backdrop|质感背景布|質感背景布|テクスチャ背景|텍스처 배경|Strukturhintergrund|Fond texturé|Fondo con textura
White Muslin|白棉布|白棉布|白モスリン|흰 무명|Weißer Musselin|Mousseline blanche|Muselina blanca
Sage Linen|灰绿亚麻|灰綠亞麻|セージリネン|세이지 린넨|Salbeileinen|Lin sauge|Lino salvia
Grey Weave|灰色编织布|灰色編織布|グレーの織物|회색 직물|Graues Gewebe|Tissage gris|Tejido gris
Kraft Paper|牛皮纸|牛皮紙|クラフト紙|크라프트지|Packpapier|Papier kraft|Papel kraft
White Concrete|白水泥|白水泥|白コンクリート|흰 콘크리트|Weißer Beton|Béton blanc|Hormigón blanco
White Marble|白大理石|白大理石|白大理石|흰 대리석|Weißer Marmor|Marbre blanc|Mármol blanco
Grey Marble|灰大理石|灰大理石|グレー大理石|회색 대리석|Grauer Marmor|Marbre gris|Mármol gris
Black Marble|黑大理石|黑大理石|黒大理石|검은 대리석|Schwarzer Marmor|Marbre noir|Mármol negro
Travertine|洞石|洞石|トラバーチン|트래버틴|Travertin|Travertin|Travertino
Slate Rock|板岩|板岩|スレート|슬레이트|Schiefer|Ardoise|Pizarra
Dark Rock|深色岩石|深色岩石|ダークロック|어두운 암석|Dunkler Fels|Roche sombre|Roca oscura
Marble Hall|大理石厅|大理石廳|大理石ホール|대리석 홀|Marmorhalle|Hall de marbre|Sala de mármol
Stone Wall|岩石墙|岩石牆|石の壁|돌벽|Steinwand|Mur de pierre|Pared de piedra
Limewash Atelier|石灰墙工作室|石灰牆工作室|ライムウォッシュ・アトリエ|라임워시 아틀리에|Kalkputz-Atelier|Atelier à la chaux|Atelier de cal
Gallery Loft|画廊 Loft|畫廊 Loft|ギャラリーロフト|갤러리 로프트|Galerie-Loft|Loft galerie|Loft galería
Terrazzo Studio|水磨石影棚|水磨石影棚|テラゾースタジオ|테라조 스튜디오|Terrazzo-Studio|Studio terrazzo|Estudio de terrazo
Heritage Loft|老建筑 Loft|老建築 Loft|ヘリテージロフト|헤리티지 로프트|Altbau-Loft|Loft patrimonial|Loft histórico
Arched|拱形|拱形|アーチ|아치형|Bogen|Cintrée|Arqueada
Skylights|天窗|天窗|天窓|천창|Oberlichter|Verrières|Claraboyas
Steel-framed roof lights: soft daylight from straight above|钢框天窗：柔和的天光从正上方下来|鋼框天窗：柔和的天光從正上方下來|スチール枠の天窓：真上からの柔らかい光|철제 천창: 위에서 내려오는 부드러운 빛|Stahl-Oberlichter: weiches Tageslicht von oben|Verrières acier : lumière douce zénithale|Claraboyas de acero: luz suave cenital
Cyc Wall|无影墙|無影牆|ホリゾント|호리존트|Hohlkehle|Cyclo|Ciclorama
Built-in white infinity cove along the back wall|后墙做一整面白色无影弧墙|後牆做一整面白色無影弧牆|奥の壁に白いホリゾントを造作|뒷벽에 흰색 호리존트 설치|Weiße Hohlkehle an der Rückwand|Cyclo blanc intégré au mur du fond|Ciclorama blanco en la pared del fondo
Linen sheer in front of the window: softens the daylight|窗前挂亚麻纱帘：让日光变柔|窗前掛亞麻紗簾：讓日光變柔|窓の前にリネンのシアー：日光を柔らかく|창 앞 리넨 시어 커튼: 햇빛을 부드럽게|Leinen-Vorhang vor dem Fenster: macht das Licht weich|Voilage en lin devant la fenêtre : adoucit la lumière|Visillo de lino: suaviza la luz
Shape|形状|形狀|形状|모양|Form|Forme|Forma
Square|方形|方形|四角|사각형|Eckig|Droite|Recta
Parisian Salon|巴黎公寓棚|巴黎公寓棚|パリのサロン|파리 살롱|Pariser Salon|Salon parisien|Salón parisino
Ceiling Height|层高|層高|天井高|천장 높이|Deckenhöhe|Hauteur sous plafond|Altura del techo
Floor to ceiling, in metres. Good daylight studios are 4–6 m|地面到天花板（米）。好的自然光影棚一般 4–6 米|地面到天花板（公尺）。好的自然光影棚一般 4–6 公尺|床から天井まで（m）。良い自然光スタジオは 4〜6 m|바닥에서 천장까지(m). 좋은 자연광 스튜디오는 4–6 m|Boden bis Decke in Metern. Gute Tageslichtstudios haben 4–6 m|Du sol au plafond, en mètres. Les bons studios lumière du jour font 4 à 6 m|Del suelo al techo, en metros. Los buenos estudios de luz natural tienen 4–6 m
Wall Mouldings|护墙板线条|護牆板線條|壁のモールディング|벽 몰딩|Wandstuck|Moulures murales|Molduras de pared
Parisian panelling: picture-frame mouldings, chair rail, tall baseboard and crown cornice|巴黎公寓式护墙板：方框线条、腰线、高踢脚线、顶角线|巴黎公寓式護牆板：方框線條、腰線、高踢腳線、頂角線|パリ風パネル：額縁モールディング、腰見切り、幅木、廻り縁|파리풍 패널: 액자 몰딩, 걸레받이, 천장 몰딩|Pariser Kassetten: Rahmenleisten, Brüstungsleiste, hohe Sockelleiste, Stuckgesims|Boiseries parisiennes : cadres, cimaise, haute plinthe et corniche|Paneles parisinos: molduras de cuadro, zócalo alto y cornisa
Shoot Folder|拍摄文件夹|拍攝資料夾|撮影フォルダ|촬영 폴더|Shooting-Ordner|Dossier de prise de vue|Carpeta de sesión
Where photos are saved. Empty = Pictures / Catchlight / today|照片存哪里。留空 = 图片 / Catchlight / 今天的日期|照片存哪裡。留空 = 圖片 / Catchlight / 今天的日期|保存先。空欄 = ピクチャ / Catchlight / 今日の日付|사진 저장 위치. 비우면 사진 / Catchlight / 오늘 날짜|Speicherort. Leer = Bilder / Catchlight / heute|Dossier des photos. Vide = Images / Catchlight / aujourd'hui|Dónde se guardan. Vacío = Imágenes / Catchlight / hoy
Quality|画质|畫質|画質|화질|Qualität|Qualité|Calidad
Full Quality|成片|成片|本番|최종|Volle Qualität|Qualité finale|Calidad final
Full resolution, full samples|全尺寸、完整采样|全尺寸、完整採樣|フルサイズ・フルサンプル|전체 해상도, 전체 샘플|Volle Auflösung und Samples|Pleine résolution, tous les échantillons|Resolución y muestras completas
Quick Proof|小样|小樣|プルーフ|빠른 시안|Schnellvorschau|Épreuve rapide|Prueba rápida
Half size, few samples: seconds per frame, for picking|一半尺寸、低采样：几秒一张，挑片用|一半尺寸、低採樣：幾秒一張，挑片用|半分サイズ・低サンプル：数秒で 1 枚、セレクト用|절반 크기, 적은 샘플: 몇 초에 한 장, 셀렉용|Halbe Größe, wenige Samples: Sekunden pro Bild, zum Auswählen|Demi-taille, peu d'échantillons : quelques secondes par image|Mitad de tamaño, pocas muestras: segundos por foto
Format|格式|格式|形式|형식|Format|Format|Formato
8-bit JPEG, quality 95|8 位 JPEG，质量 95|8 位元 JPEG，品質 95|8 ビット JPEG、品質 95|8비트 JPEG, 품질 95|8-Bit-JPEG, Qualität 95|JPEG 8 bits, qualité 95|JPEG de 8 bits, calidad 95
16-bit TIFF for retouching|16 位 TIFF，后期精修用|16 位元 TIFF，後期精修用|16 ビット TIFF、レタッチ用|16비트 TIFF, 리터칭용|16-Bit-TIFF für Retusche|TIFF 16 bits pour la retouche|TIFF de 16 bits para retoque
Live Preview While Rendering|出片时的实时预览|出片時的即時預覽|書き出し中のライブプレビュー|렌더 중 실시간 미리보기|Live-Vorschau beim Rendern|Aperçu pendant le rendu|Vista previa durante el render
Preview: lower samples|预览：降低采样|預覽：降低採樣|プレビュー：サンプルを下げる|미리보기: 샘플 낮춤|Vorschau: weniger Samples|Aperçu : moins d'échantillons|Vista previa: menos muestras
Keep the live preview, but lighter so the photo renders faster|实时预览照常，但变轻，让照片渲得更快|即時預覽照常，但變輕，讓照片算得更快|プレビューは続けつつ軽くして写真を早く書き出す|미리보기는 유지하되 가볍게 해서 사진을 더 빨리|Vorschau bleibt, aber leichter, damit das Foto schneller fertig ist|L'aperçu reste, plus léger, pour un rendu plus rapide|La vista previa sigue, más ligera, para renderizar antes
Preview: pause|预览：暂停|預覽：暫停|プレビュー：一時停止|미리보기: 일시정지|Vorschau: pausieren|Aperçu : pause|Vista previa: pausa
Switch the live preview to solid until the queue is done: fastest|队列渲完之前实时预览先换成实体显示：出片最快|佇列算完之前即時預覽先換成實體顯示：出片最快|キューが終わるまでプレビューをソリッド表示に：最速|큐가 끝날 때까지 솔리드 표시로: 가장 빠름|Vorschau bis zum Ende der Warteschlange auf Solid: am schnellsten|Aperçu en solide jusqu'à la fin de la file : le plus rapide|Vista sólida hasta terminar la cola: lo más rápido
Preview: unchanged|预览：不变|預覽：不變|プレビュー：そのまま|미리보기: 그대로|Vorschau: unverändert|Aperçu : inchangé|Vista previa: sin cambios
Both share the GPU: slower|两者共用显卡：出片慢一些|兩者共用顯示卡：出片慢一些|両方で GPU を共有：遅め|둘이 GPU를 공유: 느림|Beide teilen sich die GPU: langsamer|Les deux partagent le GPU : plus lent|Ambos comparten la GPU: más lento
Render in Window|在渲染窗口里出图|在渲染視窗裡出圖|レンダーウィンドウで書き出し|렌더 창에서 렌더|Im Renderfenster rendern|Rendu dans la fenêtre|Renderizar en ventana
Classic final render in Blender's render window (blocks until done). The shutter queues photos instead|传统方式：在 Blender 渲染窗口里出图，渲完之前不能操作。快门按钮则是排队后台出片|傳統方式：在 Blender 渲染視窗裡出圖，算完之前不能操作。快門按鈕則是排隊背景出片|従来どおりレンダーウィンドウで書き出し（終わるまで操作不可）。シャッターはキューに入れて裏で書き出す|기존 방식: 렌더 창에서 렌더(끝날 때까지 대기). 셔터는 백그라운드 대기열|Klassisch im Renderfenster (blockiert bis fertig). Der Auslöser stellt Fotos in die Warteschlange|Rendu classique dans la fenêtre (bloquant). Le déclencheur met en file d'attente|Render clásico en ventana (bloquea). El disparador pone las fotos en cola
Shoot: the frame is queued and rendered in the background at full quality, so you can keep lighting|拍一张：这一刻的画面排进队列，后台按成片画质渲染，你可以继续布光|拍一張：這一刻的畫面排進佇列，背景按成片畫質渲染，你可以繼續佈光|撮影：この瞬間をキューに入れて裏で本番画質で書き出す。ライティングを続けられる|촬영: 이 순간을 대기열에 넣고 백그라운드에서 최종 화질로 렌더. 계속 조명 작업 가능|Auslösen: das Bild wird eingereiht und im Hintergrund gerendert, du kannst weiter leuchten|Déclencher : l'image part en file et se rend en arrière-plan, vous continuez à éclairer|Disparar: la foto entra en cola y se renderiza en segundo plano mientras sigues iluminando
In queue|排队|排隊|待ち|대기|in Warteschlange|en file|en cola
Photo not found|找不到这张照片|找不到這張照片|写真が見つかりません|사진을 찾을 수 없음|Foto nicht gefunden|Photo introuvable|Foto no encontrada
View Photo|看大图|看大圖|写真を見る|사진 보기|Foto ansehen|Voir la photo|Ver foto
Open the photo in an image window|在图片窗口里打开这张照片|在圖片視窗裡打開這張照片|画像ウィンドウで開く|이미지 창에서 열기|Foto in einem Bildfenster öffnen|Ouvrir la photo dans une fenêtre image|Abrir la foto en una ventana de imagen
Still rendering|还在渲染|還在渲染|書き出し中|아직 렌더 중|Wird noch gerendert|Rendu en cours|Aún renderizando
Restore Lighting|恢复这张的布光|恢復這張的佈光|このライティングに戻す|이 조명으로 복원|Licht wiederherstellen|Restaurer l'éclairage|Restaurar iluminación
Put the lights, boards, camera and set back exactly as they were for this photo|把灯、板、相机和布景恢复成拍这张时的样子|把燈、板、相機和佈景恢復成拍這張時的樣子|ライト・レフ・カメラ・セットをこの写真の時の状態に戻す|조명, 반사판, 카메라, 세트를 이 사진 때로 되돌림|Lichter, Reflektoren, Kamera und Set wie bei diesem Foto|Remet lumières, réflecteurs, appareil et décor comme pour cette photo|Devuelve luces, paneles, cámara y set a como estaban en esta foto
Pick|标星|標星|セレクト|선택|Auswahl|Sélection|Selección
Mark this photo as a pick|把这张标成选中|把這張標成選中|この写真をセレクトにする|이 사진을 선택으로 표시|Dieses Foto auswählen|Marquer cette photo comme sélection|Marcar esta foto como seleccionada
Show in Finder|在 Finder 中显示|在 Finder 中顯示|Finder で表示|Finder에서 보기|Im Finder zeigen|Afficher dans le Finder|Mostrar en Finder
Delete Photo|删除照片|刪除照片|写真を削除|사진 삭제|Foto löschen|Supprimer la photo|Eliminar foto
Move the photo into the .deleted folder of this session (can be recovered)|挪进这次拍摄文件夹里的 .deleted（可以找回）|挪進這次拍攝資料夾裡的 .deleted（可以找回）|このセッションの .deleted フォルダへ移動（復元可）|이 세션의 .deleted 폴더로 이동(복구 가능)|In den Ordner .deleted der Session verschieben (wiederherstellbar)|Déplacer dans le dossier .deleted de la séance (récupérable)|Mover a la carpeta .deleted de la sesión (recuperable)
Cancel Queue|取消排队|取消排隊|キューを中止|대기열 취소|Warteschlange abbrechen|Annuler la file|Cancelar cola
Stop rendering the queued photos|停止渲染排队中的照片|停止渲染排隊中的照片|キュー中の書き出しを止める|대기 중인 사진 렌더 중지|Rendern der wartenden Fotos stoppen|Arrêter le rendu des photos en attente|Detener el render de las fotos en cola
Open Shoot Folder|打开拍摄文件夹|打開拍攝資料夾|撮影フォルダを開く|촬영 폴더 열기|Shooting-Ordner öffnen|Ouvrir le dossier|Abrir carpeta de sesión
Shots|拍摄|拍攝|撮影|촬영|Aufnahmen|Prises de vue|Tomas
Press the shutter to shoot|按快门开拍|按快門開拍|シャッターで撮影|셔터를 눌러 촬영|Auslöser drücken|Appuyez sur le déclencheur|Pulsa el disparador
Queued|排队中|排隊中|待機中|대기 중|Wartet|En attente|En cola
Failed|失败|失敗|失敗|실패|Fehlgeschlagen|Échec|Error
Cancelled|已取消|已取消|中止|취소됨|Abgebrochen|Annulé|Cancelado
Folder|文件夹|資料夾|フォルダ|폴더|Ordner|Dossier|Carpeta
Frame Up/Down|构图上下|構圖上下|構図の上下|구도 위아래|Bildausschnitt hoch/runter|Cadrage haut/bas|Encuadre arriba/abajo
Move the framing up or down while the camera keeps aiming at the subject. −0.17 puts the eyes on the upper third line|相机仍然对准主体，只把画面上下挪。−0.17 = 眼睛落在上三分线|相機仍然對準主體，只把畫面上下挪。−0.17 = 眼睛落在上三分線|カメラは被写体を向いたまま構図だけ上下に動かす。−0.17 で目が上 1/3 線に|카메라는 피사체를 향한 채 구도만 위아래로. −0.17이면 눈이 위쪽 1/3 선에|Ausschnitt verschieben, die Kamera zielt weiter aufs Motiv. −0,17 legt die Augen auf das obere Drittel|Déplace le cadrage, l'appareil vise toujours le sujet. −0,17 place les yeux sur le tiers supérieur|Mueve el encuadre sin dejar de apuntar al sujeto. −0,17 pone los ojos en el tercio superior
Context Menu|右键菜单|右鍵選單|コンテキストメニュー|컨텍스트 메뉴|Kontextmenü|Menu contextuel|Menú contextual
Single Net|单层黑网|單層黑網|シングルネット|싱글 넷|Single Net|Filet simple|Red simple
Double Net|双层黑网|雙層黑網|ダブルネット|더블 넷|Double Net|Filet double|Red doble
Polystyrene Board|泡沫板|泡沫板|発泡スチロール板|스티로폼 보드|Styroporplatte|Panneau polystyrène|Plancha de poliestireno
Foam Core White|白色 KT 板|白色 KT 板|白スチレンボード|흰색 폼보드|Foamboard weiß|Carton plume blanc|Cartón pluma blanco
Foam Core Black / White|黑白双面 KT 板|黑白雙面 KT 板|白黒スチレンボード|흑백 폼보드|Foamboard schwarz / weiß|Carton plume noir / blanc|Cartón pluma negro / blanco
Butterfly 6×6 Full Grid Cloth|6×6 蝴蝶布架 · 全网格布|6×6 蝴蝶布架 · 全網格布|6×6 バタフライ フルグリッドクロス|6×6 버터플라이 풀 그리드 클로스|Butterfly 6×6 Full Grid Cloth|Butterfly 6×6 grid cloth plein|Butterfly 6×6 grid cloth completo
Butterfly 6×6 1/2 Grid Cloth|6×6 蝴蝶布架 · 1/2 网格布|6×6 蝴蝶布架 · 1/2 網格布|6×6 バタフライ 1/2 グリッドクロス|6×6 버터플라이 1/2 그리드 클로스|Butterfly 6×6 1/2 Grid Cloth|Butterfly 6×6 1/2 grid cloth|Butterfly 6×6 1/2 grid cloth
Butterfly 6×6 1/4 Grid Cloth|6×6 蝴蝶布架 · 1/4 网格布|6×6 蝴蝶布架 · 1/4 網格布|6×6 バタフライ 1/4 グリッドクロス|6×6 버터플라이 1/4 그리드 클로스|Butterfly 6×6 1/4 Grid Cloth|Butterfly 6×6 1/4 grid cloth|Butterfly 6×6 1/4 grid cloth
Butterfly 6×6 Silk|6×6 蝴蝶布架 · 丝绸|6×6 蝴蝶布架 · 絲綢|6×6 バタフライ シルク|6×6 버터플라이 실크|Butterfly 6×6 Seide|Butterfly 6×6 soie|Butterfly 6×6 seda
Butterfly 8×8 Full Grid Cloth|8×8 蝴蝶布架 · 全网格布|8×8 蝴蝶布架 · 全網格布|8×8 バタフライ フルグリッドクロス|8×8 버터플라이 풀 그리드 클로스|Butterfly 8×8 Full Grid Cloth|Butterfly 8×8 grid cloth plein|Butterfly 8×8 grid cloth completo
Butterfly 8×8 Unbleached Muslin|8×8 蝴蝶布架 · 本白棉布|8×8 蝴蝶布架 · 本白棉布|8×8 バタフライ 生成りモスリン|8×8 버터플라이 무표백 머슬린|Butterfly 8×8 Nessel ungebleicht|Butterfly 8×8 mousseline écrue|Butterfly 8×8 muselina cruda
Butterfly 12×12 Full Grid Cloth|12×12 蝴蝶布架 · 全网格布|12×12 蝴蝶布架 · 全網格布|12×12 バタフライ フルグリッドクロス|12×12 버터플라이 풀 그리드 클로스|Butterfly 12×12 Full Grid Cloth|Butterfly 12×12 grid cloth plein|Butterfly 12×12 grid cloth completo
LEE 216 Frame|LEE 216 柔光纸框|LEE 216 柔光紙框|LEE 216 フレーム|LEE 216 프레임|LEE 216 Rahmen|Cadre LEE 216|Marco LEE 216
LEE 250 Frame|LEE 250 柔光纸框|LEE 250 柔光紙框|LEE 250 フレーム|LEE 250 프레임|LEE 250 Rahmen|Cadre LEE 250|Marco LEE 250
LEE 251 Frame|LEE 251 柔光纸框|LEE 251 柔光紙框|LEE 251 フレーム|LEE 251 프레임|LEE 251 Rahmen|Cadre LEE 251|Marco LEE 251
LEE 252 Frame|LEE 252 柔光纸框|LEE 252 柔光紙框|LEE 252 フレーム|LEE 252 프레임|LEE 252 Rahmen|Cadre LEE 252|Marco LEE 252
LEE 410 Opal Frost Frame|LEE 410 乳白磨砂纸框|LEE 410 乳白磨砂紙框|LEE 410 オパールフロスト フレーム|LEE 410 오팔 프로스트 프레임|LEE 410 Opal Frost Rahmen|Cadre LEE 410 Opal Frost|Marco LEE 410 Opal Frost
LEE 129 Heavy Frost Frame|LEE 129 重磨砂纸框|LEE 129 重磨砂紙框|LEE 129 ヘビーフロスト フレーム|LEE 129 헤비 프로스트 프레임|LEE 129 Heavy Frost Rahmen|Cadre LEE 129 Heavy Frost|Marco LEE 129 Heavy Frost
Tracing Paper|硫酸纸|硫酸紙|トレーシングペーパー|트레이싱지|Transparentpapier|Papier calque|Papel vegetal
Clear Glass|透明玻璃|透明玻璃|透明ガラス|투명 유리|Klarglas|Verre clair|Vidrio transparente
Frosted Glass|磨砂玻璃|磨砂玻璃|すりガラス|불투명 유리|Milchglas|Verre dépoli|Vidrio esmerilado
Opal Acrylic|乳白亚克力|乳白壓克力|乳白アクリル|오팔 아크릴|Opal-Acryl|Acrylique opale|Acrílico opal
Black Acrylic|黑色亚克力|黑色壓克力|黒アクリル|검정 아크릴|Schwarzes Acryl|Acrylique noir|Acrílico negro
White Acrylic|白色亚克力|白色壓克力|白アクリル|흰색 아크릴|Weißes Acryl|Acrylique blanc|Acrílico blanco
Cucoloris|斑驳光板|斑駁光板|ククロリス|쿠쿨로리스|Cucoloris|Cucoloris|Cucoloris
Flags|旗板|旗板|フラッグ|플래그|Flags|Drapeaux|Banderas
Nets|黑网|黑網|ネット|넷|Netze|Filets|Redes
Reflectors|反光板|反光板|レフ板|반사판|Reflektoren|Réflecteurs|Reflectores
Boards|泡沫板 / KT 板|泡沫板 / KT 板|ボード|보드|Platten|Panneaux|Paneles
Glass & Acrylic|玻璃 / 亚克力|玻璃 / 壓克力|ガラス / アクリル|유리 / 아크릴|Glas & Acryl|Verre & acrylique|Vidrio y acrílico
Set|布景|佈景|セット|세트|Set|Décor|Escenografía
LEE 216 Full White Diffusion|LEE 216 全白柔光纸|LEE 216 全白柔光紙|LEE 216 フルホワイト|LEE 216 풀 화이트|LEE 216 Full White|LEE 216 blanc plein|LEE 216 blanco completo
LEE 250 Half White Diffusion|LEE 250 半白柔光纸|LEE 250 半白柔光紙|LEE 250 ハーフホワイト|LEE 250 하프 화이트|LEE 250 Half White|LEE 250 demi-blanc|LEE 250 medio blanco
LEE 251 Quarter White Diffusion|LEE 251 1/4 白柔光纸|LEE 251 1/4 白柔光紙|LEE 251 1/4 ホワイト|LEE 251 1/4 화이트|LEE 251 Quarter White|LEE 251 quart de blanc|LEE 251 cuarto blanco
LEE 252 Eighth White Diffusion|LEE 252 1/8 白柔光纸|LEE 252 1/8 白柔光紙|LEE 252 1/8 ホワイト|LEE 252 1/8 화이트|LEE 252 Eighth White|LEE 252 huitième de blanc|LEE 252 octavo blanco
Remove Backdrop|去掉背景|移除背景|背景を外す|배경 제거|Hintergrund entfernen|Retirer le fond|Quitar fondo
Take the backdrop away and shoot against the room|去掉背景，直接用房间的墙拍|移除背景，直接用房間的牆拍|背景を外して部屋の壁で撮る|배경을 빼고 방 벽으로 촬영|Hintergrund weg, vor der Raumwand fotografieren|Retirer le fond et photographier contre le mur|Quitar el fondo y fotografiar contra la pared
Front / Back|前后|前後|前後|앞뒤|Vor / zurück|Avant / arrière|Delante / detrás
Left / Right|左右|左右|左右|좌우|Links / rechts|Gauche / droite|Izquierda / derecha
Teal arrows: orbit / distance|青绿箭头：绕主体转 / 距离|青綠箭頭：繞主體轉 / 距離|青緑の矢印：周回 / 距離|청록 화살표: 회전 / 거리|Türkis: umkreisen / Abstand|Flèches turquoise : orbite / distance|Flechas turquesa: órbita / distancia
White arrows: pan / tilt|白箭头：左右转 / 俯仰|白箭頭：左右轉 / 俯仰|白い矢印：パン / チルト|흰 화살표: 팬 / 틸트|Weiß: schwenken / neigen|Flèches blanches : pano / inclinaison|Flechas blancas: giro / inclinación
Yellow arrows: power|黄箭头：功率|黃箭頭：功率|黄色の矢印：出力|노란 화살표: 출력|Gelb: Leistung|Flèches jaunes : puissance|Flechas amarillas: potencia
Purple arrow: height|紫箭头：高度|紫箭頭：高度|紫の矢印：高さ|보라 화살표: 높이|Lila: Höhe|Flèche violette : hauteur|Flecha morada: altura
Fine|微调|微調|微調整|미세 조정|Fein|Précis|Fino
Move|移动|移動|移動|이동|Bewegen|Déplacer|Mover
Turn|转身|轉身|回転|회전|Drehen|Tourner|Girar
Numpad 0: camera view|小键盘 0：相机视角|數字鍵 0：相機視角|テンキー 0：カメラビュー|넘패드 0: 카메라 뷰|Numpad 0: Kameraansicht|Pavé num. 0 : vue caméra|Teclado num. 0: vista de cámara
White arrows: width / height|白箭头：宽 / 高|白箭頭：寬 / 高|白い矢印：幅 / 高さ|흰 화살표: 폭 / 높이|Weiß: Breite / Höhe|Flèches blanches : largeur / hauteur|Flechas blancas: ancho / alto
Purple arrow: sill height|紫箭头：离地高度|紫箭頭：離地高度|紫の矢印：窓台の高さ|보라 화살표: 창턱 높이|Lila: Brüstungshöhe|Flèche violette : allège|Flecha morada: alféizar
Teal arrow: slide along the wall|青绿箭头：沿墙移动|青綠箭頭：沿牆移動|青緑の矢印：壁沿いに移動|청록 화살표: 벽을 따라 이동|Türkis: entlang der Wand|Flèche turquoise : glisser le long du mur|Flecha turquesa: deslizar por la pared
Teal arrows: front-back / left-right|青绿箭头：前后 / 左右|青綠箭頭：前後 / 左右|青緑の矢印：前後 / 左右|청록 화살표: 앞뒤 / 좌우|Türkis: vor-zurück / links-rechts|Flèches turquoise : avant-arrière / gauche-droite|Flechas turquesa: delante-detrás / izquierda-derecha
Delete|删除|刪除|削除|삭제|Löschen|Supprimer|Eliminar
Cancel|取消|取消|キャンセル|취소|Abbrechen|Annuler|Cancelar
Capture Bar|拍摄控制条|拍攝控制條|撮影バー|촬영 바|Aufnahmeleiste|Barre de prise de vue|Barra de captura
Floating shooting controls over the camera view, like tethered capture|浮在相机画面上的拍摄控制条（像联机拍摄那样）|浮在相機畫面上的拍攝控制條（像聯機拍攝那樣）|カメラビューに浮かぶ撮影コントロール（テザー撮影風）|카메라 뷰 위의 촬영 컨트롤(테더 촬영처럼)|Schwebende Aufnahmesteuerung über der Kameraansicht|Commandes flottantes sur la vue caméra|Controles flotantes sobre la vista de cámara
Meter|测光|測光|露出計|노출계|Belichtungsmesser|Posemètre|Fotómetro
Language|语言|語言|言語|언어|Sprache|Langue|Idioma
Restart Blender to apply|重启 Blender 后生效|重新啟動 Blender 後生效|Blender の再起動後に反映|Blender를 다시 시작하면 적용|Nach Blender-Neustart aktiv|Redémarrer Blender pour appliquer|Reinicia Blender para aplicar
Follow System|跟随系统|跟隨系統|システムに合わせる|시스템 따르기|System folgen|Suivre le système|Seguir el sistema
Standard Reflector|标准罩|標準罩|標準リフレクター|표준 리플렉터|Standardreflektor|Réflecteur standard|Reflector estándar
Snoot|束光筒|束光筒|スヌート|스누트|Snoot|Snoot|Snoot
Bare Bulb|裸灯|裸燈|ベアバルブ|베어 벌브|Offene Röhre|Tube nu|Tubo desnudo
Dome Diffuser|柔光球|柔光球|ドームディフューザー|돔 디퓨저|Diffusorkuppel|Dôme diffuseur|Cúpula difusora
Fresnel Spot|菲涅尔聚光灯|菲涅爾聚光燈|フレネルスポット|프레넬 스폿|Fresnel-Spot|Spot Fresnel|Foco Fresnel
Projection Spot + Gobo|投影聚光（图案片）|投影聚光（圖案片）|プロジェクションスポット＋ゴボ|프로젝션 스폿 + 고보|Projektionsspot + Gobo|Spot de projection + gobo|Foco de proyección + gobo
Softbox|柔光箱|柔光箱|ソフトボックス|소프트박스|Softbox|Boîte à lumière|Softbox
Strip|长条柔光箱|長條柔光箱|ストリップ|스트립|Striplight|Strip|Strip
Octabox|八角柔光箱|八角柔光箱|オクタボックス|옥타박스|Octabox|Octabox|Octabox
Beauty Dish White|白色雷达罩|白色雷達罩|ビューティーディッシュ 白|뷰티 디시 화이트|Beauty Dish weiß|Bol beauté blanc|Beauty dish blanco
Beauty Dish Silver|银色雷达罩|銀色雷達罩|ビューティーディッシュ 銀|뷰티 디시 실버|Beauty Dish silber|Bol beauté argent|Beauty dish plata
Umbrella Deep White|深口白伞|深口白傘|ディープアンブレラ 白|딥 엄브렐러 화이트|Tiefer Schirm weiß|Parapluie profond blanc|Paraguas profundo blanco
Umbrella Deep Silver|深口银伞|深口銀傘|ディープアンブレラ 銀|딥 엄브렐러 실버|Tiefer Schirm silber|Parapluie profond argent|Paraguas profundo plata
Umbrella Translucent|柔光伞（透射）|柔光傘（透射）|透過アンブレラ|투과 엄브렐러|Durchlichtschirm|Parapluie translucide|Paraguas translúcido
Lantern|灯笼柔光球|燈籠柔光球|ランタン|랜턴|Laterne|Lanterne|Linterna
Black Flag|黑旗|黑旗|黒フラッグ|블랙 플래그|Abschatter schwarz|Drapeau noir|Bandera negra
Black Floppy|大黑旗|大黑旗|黒フロッピー|블랙 플로피|Floppy schwarz|Floppy noir|Floppy negro
V-Flat Black|黑色 V 板|黑色 V 板|Vフラット 黒|V플랫 블랙|V-Flat schwarz|V-flat noir|V-flat negro
Fold|折角|摺角|開き角|접는 각도|Klappwinkel|Angle de pliage|Ángulo de pliegue
Angle between the two boards of a V-flat: 0° = closed, 180° = flat|V 板两片之间的夹角：0° = 合上，180° = 展平|V 板兩片之間的夾角：0° = 合上，180° = 展平|Vフラット 2 枚の間の角度：0° = 閉じる、180° = 平ら|V플랫 두 판 사이의 각도: 0° = 닫힘, 180° = 펼침|Winkel zwischen den beiden Platten: 0° = zu, 180° = flach|Angle entre les deux panneaux : 0° = fermé, 180° = à plat|Ángulo entre los dos paneles: 0° = cerrado, 180° = plano
Slat Angle|叶片角度|葉片角度|羽根の角度|슬랫 각도|Lamellenwinkel|Angle des lames|Ángulo de las lamas
Blinds: 0° = slats level and open, larger = more closed|百叶：0° = 叶片放平全开，越大越合上|百葉：0° = 葉片放平全開，越大越合上|ブラインド：0° = 水平で全開、大きいほど閉じる|블라인드: 0° = 수평으로 열림, 클수록 닫힘|Jalousie: 0° = waagerecht und offen, größer = weiter zu|Store : 0° = lames à plat, ouvert ; plus grand = plus fermé|Persiana: 0° = lamas horizontales y abiertas; mayor = más cerrada
Keep Exposure|保持曝光|保持曝光|露出を保つ|노출 유지|Belichtung halten|Garder l'exposition|Mantener la exposición
After swapping the light or modifier, adjust the power so the meter reading at the subject stays the same|换灯头或附件后自动调功率，让主体处的测光值不变|換燈頭或配件後自動調功率，讓主體處的測光值不變|ライトやアクセサリーの交換後、被写体位置の測光値が変わらないよう出力を自動調整|조명이나 액세서리를 바꾼 뒤 피사체 위치의 측광값이 유지되도록 출력을 자동 조정|Nach dem Tausch die Leistung so anpassen, dass der Messwert am Motiv gleich bleibt|Après l'échange, ajuste la puissance pour garder la même mesure au sujet|Tras el cambio, ajusta la potencia para mantener la misma medición en el sujeto
Swap|替换|替換|交換|교체|Tauschen|Remplacer|Cambiar
Replace with this model, in place: position, aim and height stay|原地换成这个型号：位置、朝向、高度不变|原地換成這個型號：位置、朝向、高度不變|その場でこの機種に交換：位置・向き・高さはそのまま|제자리에서 이 모델로 교체: 위치, 방향, 높이 유지|An Ort und Stelle durch dieses Modell ersetzen: Position, Ausrichtung und Höhe bleiben|Remplacer sur place par ce modèle : position, orientation et hauteur conservées|Sustituir en el sitio por este modelo: posición, orientación y altura se mantienen
Swap for another model of the same kind|换成同类的其它型号|換成同類的其他型號|同じ種類の別の機種に交換|같은 종류의 다른 모델로 교체|Gegen ein anderes Modell derselben Art tauschen|Remplacer par un autre modèle du même type|Cambiar por otro modelo del mismo tipo
Other Kinds|其它类别|其他類別|ほかの種類|다른 종류|Andere Arten|Autres types|Otros tipos
Softboxes|柔光箱|柔光箱|ソフトボックス|소프트박스|Softboxen|Boîtes à lumière|Softboxes
Strip Boxes|长条柔光箱|長條柔光箱|ストリップ|스트립 박스|Striplights|Strips|Strips
Octaboxes|八角柔光箱|八角柔光箱|オクタ|옥타박스|Octaboxen|Octas|Octas
Parabolics|深口抛物线|深口拋物線|パラボリック|파라볼릭|Parabolschirme|Paraboliques|Parabólicos
Beauty Dishes|雷达罩|雷達罩|ビューティーディッシュ|뷰티 디시|Beauty Dishes|Bols beauté|Beauty dishes
Umbrellas|伞|傘|アンブレラ|엄브렐러|Schirme|Parapluies|Paraguas
Lanterns|灯笼|燈籠|ランタン|랜턴|Laternen|Lanternes|Linternas
LED Tubes & Panels|LED 灯管 / 平板|LED 燈管 / 平板|LED チューブ / パネル|LED 튜브 / 패널|LED-Röhren & -Panels|Tubes et panneaux LED|Tubos y paneles LED
Reflectors & Hard Light|反光罩 / 硬光|反光罩 / 硬光|リフレクター / 硬い光|리플렉터 / 하드 라이트|Reflektoren & hartes Licht|Réflecteurs et lumière dure|Reflectores y luz dura
Fresnel & Projection|菲涅尔 / 投影|菲涅耳 / 投影|フレネル / 投影|프레넬 / 프로젝션|Fresnel & Projektion|Fresnel et projection|Fresnel y proyección
Practicals|实用灯|實用燈|プラクティカル|실용등|Praktische Leuchten|Lampes de jeu|Luces prácticas
Fold: open / close the V-flat|折角：开合 V 板|摺角：開合 V 板|開き角：Vフラットの開閉|접는 각도: V플랫 열기 / 닫기|Klappwinkel: V-Flat öffnen / schließen|Pliage : ouvrir / fermer le V-flat|Pliegue: abrir / cerrar el V-flat
Pink arrows: fold|粉色箭头：折角|粉色箭頭：摺角|ピンクの矢印：開き角|분홍 화살표: 접는 각도|Rosa Pfeile: Klappwinkel|Flèches roses : pliage|Flechas rosas: pliegue
Teal ← →: slide along the wall|青绿 ← →：沿墙左右挪|青綠 ← →：沿牆左右挪|青緑 ← →：壁に沿って移動|청록 ← →: 벽을 따라 이동|Türkis ← →: an der Wand entlang|Turquoise ← → : glisser le long du mur|Turquesa ← →: deslizar por la pared
Purple ↑ ↓: sill height|紫色 ↑ ↓：窗台高度|紫色 ↑ ↓：窗台高度|紫 ↑ ↓：窓台の高さ|보라 ↑ ↓: 창턱 높이|Violett ↑ ↓: Brüstungshöhe|Violet ↑ ↓ : hauteur d'allège|Morado ↑ ↓: altura del alféizar
White grips on the edges: width / height|四边的白色抓手：宽 / 高|四邊的白色抓手：寬 / 高|縁の白いつまみ：幅 / 高さ|가장자리의 흰 손잡이: 폭 / 높이|Weiße Griffe an den Kanten: Breite / Höhe|Poignées blanches sur les bords : largeur / hauteur|Tiradores blancos en los bordes: ancho / alto
Slide along the wall|沿墙左右挪|沿牆左右挪|壁に沿って移動|벽을 따라 이동|An der Wand entlang schieben|Glisser le long du mur|Deslizar por la pared
Raise / lower the window (sill height)|整扇上下挪（窗台高度）|整扇上下挪（窗台高度）|窓を上下に移動（窓台の高さ）|창문 위아래 이동(창턱 높이)|Fenster höher / tiefer (Brüstungshöhe)|Monter / descendre la fenêtre (hauteur d'allège)|Subir / bajar la ventana (altura del alféizar)
Dropped to the surface below|已落到下面的面上|已落到下面的面上|下の面に落としました|아래 면으로 내렸습니다|Auf die Fläche darunter gesetzt|Posé sur la surface du dessous|Colocado en la superficie de abajo
Lifted out of the surface|已从穿模处抬回表面|已從穿模處抬回表面|めり込みを表面に戻しました|표면 위로 올렸습니다|Aus der Fläche gehoben|Remonté sur la surface|Sacado de la superficie
Snapped onto the surface|已贴合表面|已貼合表面|表面に吸着しました|표면에 붙였습니다|Auf die Fläche gesetzt|Posé sur la surface|Ajustado a la superficie
Floating|悬空|懸空|浮いています|떠 있음|Schwebt|Flotte|Flotando
Intersecting|穿模|穿模|めり込み|겹침|Durchdringt|Traverse|Atraviesa
Drop to Surface|落到下面的面上|落到下面的面上|下の面に置く|아래 면에 놓기|Auf Fläche setzen|Poser sur la surface|Bajar a la superficie
Put the selected object down on the nearest surface below it|把选中的东西放到它正下方最近的面上|把選中的東西放到它正下方最近的面上|選択したものを真下の一番近い面に置く|선택한 것을 바로 아래 가장 가까운 면에 놓기|Ausgewähltes auf die nächste Fläche darunter setzen|Poser l'objet sur la surface la plus proche en dessous|Coloca lo seleccionado en la superficie más cercana debajo
Drag: raise / lower|拖动：升降|拖動：升降|ドラッグ：上下|드래그: 올리기 / 내리기|Ziehen: heben / senken|Glisser : monter / descendre|Arrastra: subir / bajar
Drag: tilt|拖动：俯仰|拖動：俯仰|ドラッグ：チルト|드래그: 기울기|Ziehen: neigen|Glisser : incliner|Arrastra: inclinar
Placement|摆放|擺放|配置|배치|Platzieren|Placement|Colocación
Click a Part: Select Whole Product|点零件 = 选中整件|點零件 = 選中整件|パーツをクリックで製品全体を選択|부품 클릭 = 제품 전체 선택|Teil klicken: ganzes Produkt|Clic sur une pièce : tout le produit|Clic en una pieza: producto entero
Clicking any part of a product selects the whole product, so it moves as one|点产品的任何一个零件都选中整件，一起移动|點產品的任何一個零件都選中整件，一起移動|製品のどのパーツをクリックしても全体を選択し、まとめて動かせます|제품의 어느 부품을 클릭해도 전체가 선택되어 함께 움직입니다|Ein Klick auf ein Teil wählt das ganze Produkt|Un clic sur une pièce sélectionne tout le produit|Un clic en cualquier pieza selecciona todo el producto
Move / Rotate Handles|移动 / 旋转手柄|移動 / 旋轉手柄|移動 / 回転ハンドル|이동 / 회전 핸들|Verschiebe- / Drehgriffe|Poignées déplacer / pivoter|Asas mover / girar
Show move arrows and rotate rings on the selected product, no shortcuts needed|选中的产品上直接显示移动箭头和旋转圈，不用按快捷键|選中的產品上直接顯示移動箭頭和旋轉圈，不用按快捷鍵|選択した製品に移動矢印と回転リングを表示（ショートカット不要）|선택한 제품에 이동 화살표와 회전 링 표시(단축키 불필요)|Verschiebepfeile und Drehringe am gewählten Produkt|Flèches et anneaux sur le produit sélectionné|Flechas y anillos en el producto seleccionado
Rest on Surfaces|贴合表面|貼合表面|面に置く|표면에 놓기|Auf Flächen ablegen|Poser sur les surfaces|Apoyar en superficies
Warn when floating or sinking into something; on release, put it back on the surface (push it deep to drop to the surface below)|悬空或穿模时提示；松手后自动放回表面（往下压得深就落到下面一层的面上）|懸空或穿模時提示；鬆手後自動放回表面（往下壓得深就落到下面一層的面上）|浮き・めり込みを表示。離すと面に戻す（深く押すと下の面へ）|떠 있거나 겹치면 알림. 놓으면 표면으로(깊이 누르면 아래 면으로)|Warnt bei Schweben / Durchdringen; beim Loslassen auf die Fläche (tief drücken = Fläche darunter)|Avertit si flotte ou traverse ; au relâchement, posé sur la surface|Avisa si flota o atraviesa; al soltar, vuelve a la superficie
Apply Easy Controls|一键设成好上手的操作习惯|一鍵設成好上手的操作習慣|簡単操作を適用|쉬운 조작 적용|Einfache Bedienung anwenden|Appliquer les commandes simples|Aplicar controles fáciles
Orbit around the selection, zoom toward the mouse, depth-aware navigation, and move / rotate handles on selected products. Saved to your Blender preferences|绕选中的东西转视角、朝鼠标位置缩放、按深度导航，选中产品时显示移动 / 旋转手柄。存进 Blender 偏好设置|繞選中的東西轉視角、朝滑鼠位置縮放、按深度導航，選中產品時顯示移動 / 旋轉手柄。存進 Blender 偏好設定|選択物を中心に回転、マウス位置へズーム、深度ナビ、移動 / 回転ハンドル。Blender の設定に保存|선택 중심 회전, 마우스 쪽 확대, 깊이 탐색, 이동 / 회전 핸들. Blender 환경설정에 저장|Um Auswahl drehen, zur Maus zoomen, Tiefen-Navigation, Griffe. In den Blender-Einstellungen gespeichert|Orbite autour de la sélection, zoom vers la souris, poignées. Enregistré dans les préférences|Orbitar la selección, zoom al ratón, asas. Guardado en preferencias
Easy controls applied|已设好|已設好|適用しました|적용했습니다|Angewendet|Appliqué|Aplicado
Choose|选择|選擇|選択|선택|Wählen|Choisir|Elegir
Show all choices|显示全部选项|顯示全部選項|すべての選択肢|모든 선택지|Alle Optionen|Toutes les options|Todas las opciones
Household bulb|家用灯泡|家用燈泡|電球|가정용 전구|Glühbirne|Ampoule|Bombilla
Tungsten|钨丝灯|鎢絲燈|タングステン|텅스텐|Kunstlicht|Tungstène|Tungsteno
Fluorescent|荧光灯|螢光燈|蛍光灯|형광등|Leuchtstoff|Fluorescent|Fluorescente
Daylight / Flash|日光 / 闪光灯|日光 / 閃光燈|昼光 / ストロボ|주광 / 플래시|Tageslicht / Blitz|Lumière du jour / Flash|Luz día / Flash
Cloudy|阴天|陰天|曇り|흐림|Bewölkt|Nuageux|Nublado
Shade|阴影|陰影|日陰|그늘|Schatten|Ombre|Sombra
Blue sky|蓝天|藍天|青空|파란 하늘|Blauer Himmel|Ciel bleu|Cielo azul
East Wall|东墙|東牆|東の壁|동쪽 벽|Ostwand|Mur est|Pared este
West Wall|西墙|西牆|西の壁|서쪽 벽|Westwand|Mur ouest|Pared oeste
Back Wall|后墙|後牆|奥の壁|뒷벽|Rückwand|Mur du fond|Pared del fondo
Front Wall|前墙|前牆|手前の壁|앞벽|Vorderwand|Mur avant|Pared frontal
Drag this wall: move it in / out|拖动：把这面墙往外 / 往里挪|拖動：把這面牆往外 / 往裡挪|ドラッグ：この壁を外 / 内へ移動|드래그: 이 벽을 밖 / 안으로 이동|Ziehen: Wand nach außen / innen|Glisser : déplacer ce mur|Arrastra: mover esta pared
Drag: ceiling height|拖动：改层高|拖動：改層高|ドラッグ：天井高|드래그: 천장 높이|Ziehen: Deckenhöhe|Glisser : hauteur sous plafond|Arrastra: altura del techo
Power Strip Under Desk|桌下插线板|桌下插線板|机下の電源タップ|책상 아래 멀티탭|Steckdosenleiste unter dem Tisch|Multiprise sous le bureau|Regleta bajo el escritorio
Mount a power strip under the selected desk; every cable that went to the floor plugs into it, and one cable runs to a wall socket|在选中的书桌下面装一个插线板：原来垂到地上的线都插到它上面，只有一根线走到墙上的插座|在選中的書桌下面裝一個插線板：原來垂到地上的線都插到它上面，只有一根線走到牆上的插座|選んだ机の下に電源タップを取り付け、床へ垂れていたケーブルをすべて差し込み、壁のコンセントへは 1 本だけ|선택한 책상 아래에 멀티탭을 달고, 바닥으로 내려가던 케이블을 모두 꽂고, 벽 콘센트로는 한 가닥만|Steckdosenleiste unter den gewählten Tisch; alle Kabel, die zum Boden gingen, stecken darin, nur ein Kabel läuft zur Wandsteckdose|Fixe une multiprise sous le bureau choisi : tous les câbles qui allaient au sol s’y branchent, un seul câble va à la prise murale|Monta una regleta bajo el escritorio elegido: todos los cables que iban al suelo se enchufan en ella y solo uno va al enchufe de pared
Handles at Product Centre|手柄在产品中心|手柄在產品中心|ハンドルを製品の中心に|핸들을 제품 중심에|Griff in Produktmitte|Poignée au centre du produit|Manejador en el centro del producto
The move / rotate handle of a product sits in the middle of the product|产品的移动 / 旋转手柄放在产品正中间|產品的移動 / 旋轉手柄放在產品正中間|製品の移動 / 回転ハンドルを製品の中央に置く|제품의 이동 / 회전 핸들을 제품 한가운데에 둠|Der Verschiebe- / Drehgriff sitzt in der Mitte des Produkts|La poignée de déplacement / rotation est au milieu du produit|El manejador de mover / girar queda en el centro del producto
Auto Cable Routing|自动走线|自動走線|ケーブル自動配線|자동 케이블 배선|Automatische Kabelführung|Câblage automatique|Cableado automático
When a product moves, its cables are laid again from port to port|产品挪动后，连着它的线自动从接口到接口重新走|產品挪動後，連著它的線自動從接口到接口重新走|製品を動かすと、つながったケーブルを端子から端子へ引き直す|제품을 옮기면 연결된 케이블을 단자에서 단자로 다시 배선|Wird ein Produkt bewegt, werden seine Kabel neu von Anschluss zu Anschluss verlegt|Quand un produit bouge, ses câbles sont reposés de prise à prise|Al mover un producto, sus cables se vuelven a tender de puerto a puerto
Handles to Product Centres|所有手柄放回产品中心|所有手柄放回產品中心|すべてのハンドルを製品の中心へ|모든 핸들을 제품 중심으로|Alle Griffe in die Produktmitte|Toutes les poignées au centre|Todos los manejadores al centro
Move every product handle (and part origin) to the middle of the product, without moving anything|把每个产品的手柄（和零件原点）放到产品正中间，东西本身不动|把每個產品的手柄（和零件原點）放到產品正中間，東西本身不動|各製品のハンドル（と部品の原点）を製品の中央へ。物は動かない|각 제품의 핸들(과 부품 원점)을 제품 한가운데로, 물체는 그대로|Jeden Produktgriff (und Teil-Ursprung) in die Produktmitte setzen, ohne etwas zu bewegen|Place chaque poignée (et origine de pièce) au milieu du produit, sans rien déplacer|Lleva cada manejador (y origen de pieza) al centro del producto, sin mover nada
Re-route All Cables|全部重新走线|全部重新走線|すべて配線し直す|모든 케이블 다시 배선|Alle Kabel neu verlegen|Reposer tous les câbles|Volver a tender todos los cables
Lay every cable again from port to port: along the surface, over the back edge, down to the next level|每根线从接口到接口重新走：贴着台面、翻过后沿、垂到下一层|每根線從接口到接口重新走：貼著台面、翻過後沿、垂到下一層|すべてのケーブルを端子から端子へ：面に沿って、奥の縁を越え、下の段へ|모든 케이블을 단자에서 단자로: 면을 따라, 뒤 가장자리를 넘어 아래 층으로|Jedes Kabel neu von Anschluss zu Anschluss: auf der Fläche, über die Hinterkante, hinunter zur nächsten Ebene|Chaque câble de prise à prise : sur la surface, par le bord arrière, jusqu’au niveau inférieur|Cada cable de puerto a puerto: por la superficie, sobre el borde trasero, hasta el nivel inferior
Hide Ceiling|隐藏天花板|隱藏天花板|天井を隠す|천장 숨기기|Decke ausblenden|Masquer le plafond|Ocultar techo
Ceiling, beams and skylights stay out of the camera and the viewport (outline only, not clickable) but still bounce and block light|天花板、横梁、天窗对相机和视图隐藏（只留轮廓线、点不中），仍然参与反光挡光|天花板、橫梁、天窗對相機和視圖隱藏（只留輪廓線、點不中），仍然參與反光擋光|天井・梁・天窓はカメラとビューに映らない（輪郭線のみ・選択不可）が、反射と遮光には効く|천장·보·천창은 카메라와 뷰에서 숨김(윤곽선만, 선택 불가), 반사·차광은 그대로|Decke, Balken und Oberlichter sind für Kamera und Ansicht unsichtbar (nur Umriss, nicht wählbar), reflektieren und blockieren aber weiter Licht|Plafond, poutres et verrières invisibles pour la caméra et la vue (contour seul, non sélectionnables), mais ils renvoient et bloquent toujours la lumière|Techo, vigas y claraboyas no se ven en cámara ni en la vista (solo contorno, no seleccionables) pero siguen reflejando y bloqueando la luz
Drag this edge: width|拖这条边：改宽度|拖這條邊：改寬度|この縁をドラッグ：幅|이 가장자리를 드래그: 폭|Diese Kante ziehen: Breite|Tirer ce bord : largeur|Arrastra este borde: ancho
Drag this edge: height|拖这条边：改高度|拖這條邊：改高度|この縁をドラッグ：高さ|이 가장자리를 드래그: 높이|Diese Kante ziehen: Höhe|Tirer ce bord : hauteur|Arrastra este borde: alto
Drag this edge: sill and height|拖这条边：改窗台和高度|拖這條邊：改窗台和高度|この縁をドラッグ：窓台と高さ|이 가장자리를 드래그: 창턱과 높이|Diese Kante ziehen: Brüstung und Höhe|Tirer ce bord : allège et hauteur|Arrastra este borde: alféizar y alto
Along the Wall|沿墙位置|沿牆位置|壁沿いの位置|벽 위치|Position an der Wand|Position sur le mur|Posición en la pared
V-Flat Silver|银色 V 板|銀色 V 板|Vフラット 銀|V플랫 실버|V-Flat silber|V-flat argent|V-flat plateado
Use This Camera|用这台相机|用這台相機|このカメラを使う|이 카메라 사용|Diese Kamera nutzen|Utiliser cet appareil|Usar esta cámara
In Use|在用|使用中|使用中|사용 중|Aktiv|En service|En uso
Look through this camera|用这台相机取景|用這台相機取景|このカメラで見る|이 카메라로 보기|Durch diese Kamera sehen|Voir par cet appareil|Ver por esta cámara
Look through this camera: the camera view and the shutter switch to it|用这台相机取景：相机视角和快门都换到这一台|用這台相機取景：相機視角和快門都換到這一台|このカメラで見る：カメラビューとシャッターが切り替わります|이 카메라로 보기: 카메라 뷰와 셔터가 이 카메라로 바뀝니다|Durch diese Kamera sehen: Kameraansicht und Auslöser wechseln zu ihr|Voir par cet appareil : la vue caméra et le déclencheur y passent|Ver por esta cámara: la vista y el disparador pasan a ella
Move this camera one step|把这台相机挪一步|把這台相機挪一步|このカメラを 1 ステップ動かす|이 카메라를 한 단계 이동|Diese Kamera um einen Schritt bewegen|Déplacer cet appareil d’un pas|Mover esta cámara un paso
Step|每次移动|每次移動|ステップ|이동 간격|Schritt|Pas|Paso
How far each press of the move buttons goes|每按一次移动按钮走多远|每按一次移動按鈕走多遠|移動ボタン 1 回で動く距離|이동 버튼을 한 번 누를 때 움직이는 거리|Wie weit jeder Klick auf die Bewegungstasten geht|Distance parcourue à chaque appui|Cuánto avanza cada pulsación
Forward|前进|前進|前へ|앞으로|Vor|Avancer|Adelante
Back|后退|後退|後ろへ|뒤로|Zurück|Reculer|Atrás
Left|左移|左移|左へ|왼쪽|Links|Gauche|Izquierda
Right|右移|右移|右へ|오른쪽|Rechts|Droite|Derecha
Up|升高|升高|上へ|위로|Hoch|Monter|Subir
Down|降低|降低|下へ|아래로|Runter|Descendre|Bajar
Another Camera|再加一台相机|再加一台相機|カメラを追加|카메라 추가|Weitere Kamera|Autre appareil|Otra cámara
Focal length: drag forward to zoom in|焦距：往前拖 = 推近|焦距：往前拖 = 推近|焦点距離：前へドラッグでズームイン|초점 거리: 앞으로 끌면 줌 인|Brennweite: nach vorn ziehen = heranzoomen|Focale : glisser vers l’avant pour zoomer|Focal: arrastra hacia delante para acercar
Yellow arrows: focal length|黄色箭头：焦距|黃色箭頭：焦距|黄色の矢印：焦点距離|노란 화살표: 초점 거리|Gelbe Pfeile: Brennweite|Flèches jaunes : focale|Flechas amarillas: focal
Eye button: look through this camera|眼睛按钮：用这台相机取景|眼睛按鈕：用這台相機取景|目のボタン：このカメラで見る|눈 버튼: 이 카메라로 보기|Auge: durch diese Kamera sehen|Œil : voir par cet appareil|Ojo: ver por esta cámara
V-Flat White|白色 V 板|白色 V 板|Vフラット 白|V플랫 화이트|V-Flat weiß|V-flat blanc|V-flat blanco
White Card|白卡|白卡|白カード|화이트 카드|Weiße Karte|Carton blanc|Cartulina blanca
White Board|白色泡沫板|白色泡棉板|白ボード|화이트 보드|Weiße Platte|Panneau blanc|Panel blanco
White Reflector|白色反光板|白色反光板|白レフ|화이트 반사판|Reflektor weiß|Réflecteur blanc|Reflector blanco
Silver Reflector|银色反光板|銀色反光板|銀レフ|실버 반사판|Reflektor silber|Réflecteur argent|Reflector plata
Gold Reflector|金色反光板|金色反光板|金レフ|골드 반사판|Reflektor gold|Réflecteur or|Reflector dorado
Mirror|小镜子|小鏡子|ミラー|거울|Spiegel|Miroir|Espejo
Scrim|柔光屏|柔光屏|スクリム|스크림|Diffusorrahmen|Cadre diffuseur|Marco difusor
Diffusion Paper|柔光纸|柔光紙|ディフュージョンペーパー|디퓨전 페이퍼|Diffusionspapier|Papier diffuseur|Papel difusor
Sheer Curtain|纱帘|紗簾|レースカーテン|시어 커튼|Gardine|Voilage|Visillo
Window Blinds|百叶窗|百葉窗|ブラインド|블라인드|Jalousie|Store vénitien|Persiana
Window Frame|窗框|窗框|窓枠|창틀|Fensterrahmen|Cadre de fenêtre|Marco de ventana
None|无|無|なし|없음|Keine|Aucun|Ninguno
Window|窗格|窗格|窓|창문|Fenster|Fenêtre|Ventana
Blinds|百叶|百葉|ブラインド|블라인드|Jalousie|Store|Persiana
Leaves|树影|樹影|木漏れ日|나뭇잎|Blätter|Feuillage|Hojas
Slit|狭缝|狹縫|スリット|슬릿|Schlitz|Fente|Rendija
Dots|圆点|圓點|ドット|도트|Punkte|Points|Puntos
No Gel|不加色片|不加色片|フィルターなし|젤 없음|Keine Folie|Sans gel|Sin gel
Full CTO|全 CTO（暖）|全 CTO（暖）|フル CTO|풀 CTO|Voll-CTO|CTO complet|CTO completo
1/2 CTO|半 CTO|半 CTO|1/2 CTO|1/2 CTO|1/2 CTO|1/2 CTO|1/2 CTO
Full CTB|全 CTB（冷）|全 CTB（冷）|フル CTB|풀 CTB|Voll-CTB|CTB complet|CTB completo
1/2 CTB|半 CTB|半 CTB|1/2 CTB|1/2 CTB|1/2 CTB|1/2 CTB|1/2 CTB
Red|红|紅|赤|빨강|Rot|Rouge|Rojo
Orange|橙|橙|オレンジ|주황|Orange|Orange|Naranja
Yellow|黄|黃|黄|노랑|Gelb|Jaune|Amarillo
Green|绿|綠|緑|초록|Grün|Vert|Verde
Cyan|青|青|シアン|청록|Cyan|Cyan|Cian
Blue|蓝|藍|青|파랑|Blau|Bleu|Azul
Purple|紫|紫|紫|보라|Violett|Violet|Morado
Magenta|洋红|洋紅|マゼンタ|마젠타|Magenta|Magenta|Magenta
Pink|粉|粉|ピンク|분홍|Rosa|Rose|Rosa
Custom|自定义|自訂|カスタム|사용자 지정|Eigene|Personnalisé|Personalizado
Paper|背景纸|背景紙|ペーパー|페이퍼|Papier|Papier|Papel
Seamless Paper|无缝背景纸|無縫背景紙|バックペーパー|배경지|Hintergrundkarton|Fond papier|Fondo de papel
Move Camera|移动相机|移動相機|カメラを動かす|카메라 이동|Kamera bewegen|Déplacer l'appareil|Mover cámara
In the camera view, drag to move the camera around the subject and scroll to move it closer or farther|在相机视角里拖动：相机绕主体移动；滚轮：推近或拉远|在相機視角裡拖曳：相機繞主體移動；滾輪：推近或拉遠|カメラビューでドラッグ：被写体の周りを移動、スクロール：前後|카메라 뷰에서 드래그: 피사체 주위로 이동, 스크롤: 가까이/멀리|In der Kameraansicht ziehen: Kamera um das Motiv bewegen; scrollen: näher oder weiter|Dans la vue caméra, glisser : tourner autour du sujet ; molette : avancer ou reculer|En la vista de cámara, arrastrar: mover la cámara alrededor del sujeto; rueda: acercar o alejar
Drag: move the camera around the subject|拖动：相机绕主体移动|拖曳：相機繞主體移動|ドラッグ：被写体の周りを移動|드래그: 피사체 주위로 이동|Ziehen: Kamera um das Motiv bewegen|Glisser : tourner autour du sujet|Arrastrar: mover la cámara alrededor del sujeto
Closer / farther|推近 / 拉远|推近 / 拉遠|近づく / 離れる|가까이 / 멀리|Näher / weiter|Avancer / reculer|Acercar / alejar
Aspect|画幅|畫幅|アスペクト比|화면비|Format|Format|Formato
Picture shape. The sensor is cropped, like the aspect setting in a camera|照片的长宽比例。和相机里的画幅设置一样，是裁切传感器|照片的長寬比例。和相機裡的畫幅設定一樣，是裁切感光元件|写真の縦横比。カメラのアスペクト設定と同じくセンサーをクロップします|사진의 가로세로 비율. 카메라의 화면비 설정처럼 센서를 크롭합니다|Bildform. Der Sensor wird beschnitten, wie bei der Formateinstellung der Kamera|Forme de l'image. Le capteur est recadré, comme le réglage de format d'un appareil|Forma de la imagen. El sensor se recorta, como el ajuste de formato de una cámara
Change the picture shape, or turn the camera between horizontal and vertical|换画幅比例，或者横拍 / 竖拍切换|換畫幅比例，或橫拍 / 直拍切換|アスペクト比の変更、または横位置 / 縦位置の切り替え|화면비 변경 또는 가로 / 세로 전환|Bildformat ändern oder zwischen Quer- und Hochformat wechseln|Changer le format, ou basculer entre horizontal et vertical|Cambiar el formato, o girar entre horizontal y vertical
Yellow wedge: power, drag up / down|黄色楔形条：功率，往上拖加、往下拖减|黃色楔形條：功率，往上拖加、往下拖減|黄色のくさび：出力（上下にドラッグ）|노란 쐐기: 출력 (위아래로 드래그)|Gelber Keil: Leistung, nach oben / unten ziehen|Coin jaune : puissance, glisser haut / bas|Cuña amarilla: potencia, arrastrar arriba / abajo
Aim at the subject (click to lock / free)|对准主体（点一下：锁定 / 松开）|對準主體（點一下：鎖定 / 鬆開）|被写体に向ける（クリックで固定 / 解除）|피사체 조준 (클릭: 고정 / 해제)|Auf das Motiv richten (Klick: fest / frei)|Viser le sujet (clic : verrouiller / libérer)|Apuntar al sujeto (clic: fijar / soltar)
Light on / off|开灯 / 关灯|開燈 / 關燈|ライト オン / オフ|조명 켜기 / 끄기|Licht an / aus|Lumière marche / arrêt|Luz encendida / apagada
Solo: only this light on|单独亮：只开这一盏灯|單獨亮：只開這一盞燈|ソロ：このライトだけ点灯|솔로: 이 조명만 켜기|Solo: nur dieses Licht an|Solo : seulement cette lumière|Solo: solo esta luz encendida
Floor|地面|地面|床|바닥|Boden|Sol|Suelo
Painted Canvas|手绘油画布|手繪油畫布|ペイントキャンバス|페인트 캔버스|Gemalte Leinwand|Toile peinte|Lienzo pintado
Cyc|无影墙|無影牆|ホリゾント|호리존|Hohlkehle|Cyclo|Ciclorama
Cyclorama|无影墙（圆弧墙）|無影牆（圓弧牆）|ホリゾント|호리존트|Hohlkehle|Cyclorama|Ciclorama
Black|全黑|全黑|黒|블랙|Schwarz|Noir|Negro
Black Void|全黑空间|全黑空間|黒バック|블랙 보이드|Schwarzer Raum|Vide noir|Vacío negro
Three-Point|三点布光|三點佈光|三点照明|3점 조명|Dreipunktlicht|Trois points|Tres puntos
Rembrandt|伦勃朗光|林布蘭光|レンブラント|렘브란트|Rembrandt|Rembrandt|Rembrandt
Butterfly|蝴蝶光|蝴蝶光|バタフライ|버터플라이|Butterfly|Papillon|Mariposa
Clamshell|蚌壳光|蚌殼光|クラムシェル|클램셸|Clamshell|Clamshell|Clamshell
Split|分割光|分割光|スプリット|스플릿|Split|Split|Dividida
Loop|环形光|環形光|ループ|루프|Loop|Loop|Loop
Double Rim|双轮廓光|雙輪廓光|ダブルリム|더블 림|Doppeltes Kantenlicht|Double contre-jour|Doble contra
High Key|高调白底|高調白底|ハイキー|하이키|High Key|High key|Clave alta
Low Key|低调暗调|低調暗調|ローキー|로우키|Low Key|Low key|Clave baja
Product Top Light|产品顶光|產品頂光|商品トップライト|제품 탑 라이트|Produkt-Oberlicht|Produit, lumière zénithale|Producto, luz cenital
Window Light|窗光（投影）|窗光（投影）|窓明かり|창문 빛|Fensterlicht|Lumière de fenêtre|Luz de ventana
Key|主光|主光|キー|키|Hauptlicht|Principale|Principal
Fill|辅光|輔光|フィル|필|Aufheller|Débouchage|Relleno
Rim|轮廓光|輪廓光|リム|림|Kante|Contre-jour|Contra
Rim L|左轮廓光|左輪廓光|リム 左|림 좌|Kante L|Contre G|Contra I
Rim R|右轮廓光|右輪廓光|リム 右|림 우|Kante R|Contre D|Contra D
Background L|背景灯 左|背景燈 左|背景 左|배경 좌|Hintergrund L|Fond G|Fondo I
Background R|背景灯 右|背景燈 右|背景 右|배경 우|Hintergrund R|Fond D|Fondo D
Top|顶光|頂光|トップ|탑|Oben|Zénith|Cenital
Edge|侧逆光|側逆光|エッジ|엣지|Kante|Bord|Borde
Sun|阳光|陽光|太陽|태양|Sonne|Soleil|Sol
Super White|超白|超白
Arctic White|冷白|冷白
Ivory|象牙白|象牙白
Fashion Grey|浅灰|淺灰
Storm Grey|风暴灰|風暴灰
Neutral Grey|中性灰|中性灰
Thunder Grey|深灰|深灰
Beige|米色|米色
Sand|沙色|沙色
Suede|麂皮棕|麂皮棕
Cocoa|可可棕|可可棕
Deep Yellow|深黄|深黃
Canary|柠檬黄|檸檬黃
Primary Red|正红|正紅
Crimson|深红|深紅
Coral|珊瑚|珊瑚
Carnation Pink|浅粉|淺粉
Lilac|淡紫|淡紫
Navy|藏青|藏青
Studio Blue|影棚蓝|攝影棚藍
Sky Blue|天蓝|天藍
Blue Mist|雾蓝|霧藍
Teal|青绿|青綠
Mint Green|薄荷绿|薄荷綠
Evergreen|墨绿|墨綠
Olive|橄榄绿|橄欖綠
Chroma Green|抠像绿|摳像綠
Old Master Grey|古典灰|古典灰
Charcoal|炭黑|炭黑
Warm Brown|暖棕|暖棕
Sandstone|砂岩|砂岩
Sage|灰绿|灰綠
Blue Grey|蓝灰|藍灰
Midnight Blue|午夜蓝|午夜藍
Burgundy|酒红|酒紅
Dusty Rose|灰粉|灰粉
Ochre|赭黄|赭黃
Cream|奶油白|奶油白
"""

_LANGS = ('zh_HANS', 'zh_HANT', 'ja', 'ko', 'de', 'fr', 'es')
TR = {}
for _line in _ROWS.strip().splitlines():
    _c = _line.split('|')
    TR[_c[0]] = {k: v for k, v in zip(_LANGS, _c[1:]) if v}
# 可以只翻前缀的器材名（后面跟尺寸）
PREFIXES = sorted([k for k in TR if k in (
    'Standard Reflector', 'Softbox', 'Strip', 'Octabox', 'Beauty Dish White', 'Beauty Dish Silver',
    'Umbrella Deep White', 'Umbrella Deep Silver', 'Umbrella Translucent', 'Lantern', 'Black Flag',
    'Black Floppy', 'V-Flat Black', 'V-Flat White', 'V-Flat Silver', 'White Card', 'White Board', 'White Reflector',
    'Silver Reflector', 'Gold Reflector', 'Mirror', 'Scrim', 'Diffusion Paper', 'Sheer Curtain',
    'Window Blinds', 'Window Frame', 'LED Tube', 'LED Panel', 'Single Net', 'Double Net', 'Polystyrene Board',
    'Foam Core White', 'Foam Core Black / White', 'LEE 216 Frame', 'LEE 250 Frame', 'LEE 251 Frame', 'LEE 252 Frame',
    'LEE 410 Opal Frost Frame', 'LEE 129 Heavy Frost Frame', 'Tracing Paper', 'Clear Glass', 'Frosted Glass',
    'Opal Acrylic', 'Black Acrylic', 'White Acrylic', 'Cucoloris')], key=len, reverse=True)
