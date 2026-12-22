/**
 * 根据景点名称、城市与分类，智能匹配手绘水彩插画封面（复用 public/maps/ 资源）。
 */
export function getSpotCoverUrl(spot) {
  const txt = `${spot?.name || ''} ${spot?.city || ''} ${spot?.category || ''} ${spot?.description || ''}`
  if (/(海|岛|滩|湾|栈桥|阿那亚|鼓浪屿|平潭|三亚|秦皇岛|青岛|大连)/.test(txt)) {
    return '/maps/map-coastal.jpg'
  }
  if (/(迪士尼|环球|长隆|冰雪|乐园|世界之窗|熊猫|植物园)/.test(txt)) {
    return '/maps/map-themepark.jpg'
  }
  if (/(古镇|水乡|西湖|漓江|遇龙河|洱海|湿地|玄武湖|瘦西湖|白洋淀|小七孔|九寨|湖|河)/.test(txt)) {
    return '/maps/map-watertown.jpg'
  }
  if (/(美食|街|巷|夜市|城隍庙|夫子庙|回民街|坡子街|粮道街|西街|解放碑)/.test(txt)) {
    return '/maps/map-foodstreet.jpg'
  }
  if (/(山|峰|峡|谷|瀑|草原|丹霞|沙漠|雪山|索道|长城)/.test(txt)) {
    return '/maps/map-mountain.jpg'
  }
  if (/(宫|陵|寺|庙|塔|园|城|阁|楼|窟|博物|遗址|书院|关)/.test(txt)) {
    return '/maps/map-heritage.jpg'
  }
  return '/maps/map-urban.jpg'
}

export function getSpotCoverStyle(spot) {
  const url = getSpotCoverUrl(spot)
  return {
    backgroundImage: `linear-gradient(180deg, rgba(15,23,42,0.42) 0%, rgba(15,23,42,0.12) 45%, rgba(15,23,42,0.58) 100%), url(${url})`,
    backgroundSize: 'cover',
    backgroundPosition: 'center',
  }
}
