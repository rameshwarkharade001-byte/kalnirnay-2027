const R2D = 180 / Math.PI, D2R = Math.PI / 180;
function norm(a){ a %= 360; return a < 0 ? a + 360 : a; }

function toJD(y, m, d, hrIST){
  let ut = hrIST - 5.5;
  let dd = d + ut / 24;
  if(m <= 2){ y -= 1; m += 12; }
  let A = Math.floor(y / 100);
  let B = 2 - A + Math.floor(A / 4);
  return Math.floor(365.25 * (y + 4716)) + Math.floor(30.6001 * (m + 1)) + dd + B - 1524.5;
}

function sunLon(jd){
  let T = (jd - 2451545.0) / 36525.0;
  let L0 = norm(280.46646 + 36000.76983 * T + 0.0003032 * T * T);
  let M = norm(357.52911 + 35999.05029 * T - 0.0001537 * T * T);
  let C = (1.914602 - 0.004817 * T) * Math.sin(M * D2R) + 0.019993 * Math.sin(2 * M * D2R) + 0.000289 * Math.sin(3 * M * D2R);
  return norm(L0 + C);
}

function moonLon(jd){
  let T = (jd - 2451545.0) / 36525.0;
  let Lp = norm(218.3164477 + 481267.88123421 * T);
  let D  = norm(297.8501921 + 445267.1114034 * T);
  let M  = norm(357.5291092 + 35999.0502909 * T);
  let Mp = norm(134.9633964 + 477198.8675055 * T);
  let F  = norm(93.2720950  + 483202.0175233 * T);
  let lon = Lp
    + 6.288774 * Math.sin(Mp * D2R)
    + 1.274027 * Math.sin((2*D - Mp) * D2R)
    + 0.658314 * Math.sin(2*D * D2R)
    + 0.213618 * Math.sin(2*Mp * D2R)
    - 0.185116 * Math.sin(M * D2R)
    - 0.114332 * Math.sin(2*F * D2R)
    + 0.058793 * Math.sin((2*D - 2*Mp) * D2R)
    + 0.057066 * Math.sin((2*D - M - Mp) * D2R)
    + 0.053322 * Math.sin((2*D + Mp) * D2R)
    + 0.045758 * Math.sin((2*D - M) * D2R)
    - 0.040923 * Math.sin((M - Mp) * D2R)
    - 0.034720 * Math.sin(D * D2R)
    - 0.030383 * Math.sin((M + Mp) * D2R)
    + 0.015327 * Math.sin((2*D - 2*F) * D2R);
  return norm(lon);
}

const AYANAMSHA_2027 = 24.24;
function tithiAngle(jd){ return norm(moonLon(jd) - sunLon(jd)); }
function sidMoon(jd){ return norm(moonLon(jd) - AYANAMSHA_2027); }
function sidSun(jd){ return norm(sunLon(jd) - AYANAMSHA_2027); }

function fmtTime(hr){
  let nextDay = hr >= 24 ? '+' : (hr < 0 ? '-' : '');
  let h = ((hr % 24) + 24) % 24;
  let hh = Math.floor(h), mm = Math.round((h - hh) * 60);
  if(mm === 60){ hh = (hh + 1) % 24; mm = 0; }
  let ampm = hh >= 12 ? 'PM' : 'AM';
  let h12 = hh % 12 || 12;
  return `${String(h12).padStart(2,'0')}:${String(mm).padStart(2,'0')} ${ampm}${nextDay}`;
}

function findCrossing(jdStart, targetDeg, dir, fn){
  let step = dir / 24; // 1 hour
  let prev = fn(jdStart);
  for(let i = 1; i <= 32; i++){
    let jd2 = jdStart + i * step;
    let cur = fn(jd2);
    let d1 = norm(targetDeg - prev), d2 = norm(targetDeg - cur);
    let crossed = dir > 0 ? (d1 < 40 && d2 > 320) : (d1 > 320 && d2 < 40);
    if(crossed){
      let lo = jd2 - step, hi = jd2;
      for(let b = 0; b < 12; b++){
        let mid = (lo + hi) / 2;
        let dm = norm(targetDeg - fn(mid));
        if(dir > 0 ? (dm < 180) : (dm > 180)) lo = mid; else hi = mid;
      }
      return (lo + hi) / 2;
    }
    prev = cur;
  }
  return null;
}

function getSunTimes(y, m, d){
  let jd = toJD(y, m, d, 12);
  let sLon = sunLon(jd);
  let dec = Math.asin(Math.sin(23.44 * D2R) * Math.sin(sLon * D2R));
  let lat = 19.75 * D2R, lon = 75.71; // Maharashtra center
  let cosH = (Math.sin(-0.833 * D2R) - Math.sin(lat) * Math.sin(dec)) / (Math.cos(lat) * Math.cos(dec));
  let H = Math.acos(Math.max(-1, Math.min(1, cosH))) * R2D / 15;
  let B = (360 / 365) * ((m * 30 + d) - 81) * D2R;
  let EoT = 9.87 * Math.sin(2*B) - 7.53 * Math.cos(B) - 1.5 * Math.sin(B);
  let noon = 12 + (82.5 - lon) / 15 - EoT / 60;
  return { rise: fmtTime(noon - H), set: fmtTime(noon + H), riseHr: noon - H };
}

const TITHI_NAMES = {
  mr:['प्रतिपदा','द्वितीया','तृतीया','चतुर्थी','पंचमी','षष्ठी','सप्तमी','अष्टमी','नवमी','दशमी','एकादशी','द्वादशी','त्रयोदशी','चतुर्दशी','पौर्णिमा','प्रतिपदा','द्वितीया','तृतीया','चतुर्थी','पंचमी','षष्ठी','सप्तमी','अष्टमी','नवमी','दशमी','एकादशी','द्वादशी','त्रयोदशी','चतुर्दशी','अमावस्या'],
  hi:['प्रतिपदा','द्वितीया','तृतीया','चतुर्थी','पंचमी','षष्ठी','सप्तमी','अष्टमी','नवमी','दशमी','एकादशी','द्वादशी','त्रयोदशी','चतुर्दशी','पूर्णिमा','प्रतिपदा','द्वितीया','तृतीया','चतुर्थी','पंचमी','षष्ठी','सप्तमी','अष्टमी','नवमी','दशमी','एकादशी','द्वादशी','त्रयोदशी','चतुर्दशी','अमावस्या'],
  en:['Pratipada','Dwitiya','Tritiya','Chaturthi','Panchami','Shashthi','Saptami','Ashtami','Navami','Dashami','Ekadashi','Dwadashi','Trayodashi','Chaturdashi','Pournima','Pratipada','Dwitiya','Tritiya','Chaturthi','Panchami','Shashthi','Saptami','Ashtami','Navami','Dashami','Ekadashi','Dwadashi','Trayodashi','Chaturdashi','Amavasya']
};
const NAK_NAMES = {
  mr:['अश्विनी','भरणी','कृत्तिका','रोहिणी','मृगशीर्ष','आर्द्रा','पुनर्वसू','पुष्य','आश्लेषा','मघा','पूर्वा फाल्गुनी','उत्तरा फाल्गुनी','हस्त','चित्रा','स्वाती','विशाखा','अनुराधा','ज्येष्ठा','मूळ','पूर्वाषाढा','उत्तराषाढा','श्रवण','धनिष्ठा','शततारका','पूर्वा भाद्रपदा','उत्तरा भाद्रपदा','रेवती'],
  hi:['अश्विनी','भरणी','कृत्तिका','रोहिणी','मृगशिरा','आर्द्रा','पुनर्वसु','पुष्य','आश्लेषा','मघा','पूर्वाफाल्गुनी','उत्तराफाल्गुनी','हस्त','चित्रा','स्वाति','विशाखा','अनुराधा','ज्येष्ठा','मूल','पूर्वाषाढा','उत्तराषाढा','श्रवण','धनिष्ठा','शतभिषा','पूर्वाभाद्रपद','उत्तराभाद्रपद','रेवती'],
  en:['Ashwini','Bharani','Krittika','Rohini','Mrigashira','Ardra','Punarvasu','Pushya','Ashlesha','Magha','Purva Phalguni','Uttara Phalguni','Hasta','Chitra','Swati','Vishakha','Anuradha','Jyeshtha','Mula','Purva Ashadha','Uttara Ashadha','Shravana','Dhanishta','Shatabhisha','Purva Bhadrapada','Uttara Bhadrapada','Revati']
};
const YOGA_NAMES = ['विष्कंभ','प्रीती','आयुष्मान','सौभाग्य','शोभन','अतिगंड','सुकर्मा','धृती','शूल','गंड','वृद्धी','ध्रुव','व्याघात','हर्षण','वज्र','सिद्धी','व्यतीपात','वरीयान','परिघ','शिव','सिद्ध','साध्य','शुभ','शुक्ल','ब्रह्म','इंद्र','वैधृती'];
const RASHI_SHORT = {
  mr:['मेष','वृषभ','मिथुन','कर्क','सिंह','कन्या','तूळ','वृश्चिक','धनु','मकर','कुंभ','मीन'],
  hi:['मेष','वृषभ','मिथुन','कर्क','सिंह','कन्या','तुला','वृश्चिक','धनु','मकर','कुंभ','मीन'],
  en:['Aries','Taurus','Gemini','Cancer','Leo','Virgo','Libra','Scorpio','Sagittarius','Capricorn','Aquarius','Pisces']
};
const RAHU_KAAL = ['04:30 PM - 06:00 PM','07:30 AM - 09:00 AM','03:00 PM - 04:30 PM','12:00 PM - 01:30 PM','01:30 PM - 03:00 PM','10:30 AM - 12:00 PM','09:00 AM - 10:30 AM'];

function getDayPanchang(y, m0, d, lang){
  let m = m0 + 1;
  let sun = getSunTimes(y, m, d);
  let jdRise = toJD(y, m, d, sun.riseHr);
  let jdBase = toJD(y, m, d, 0);
  let tAng = tithiAngle(jdRise);
  let tIdx = Math.floor(tAng / 12);
  let paksha = tIdx < 15 ? (lang==='en'?'Shukla ':'शु. ') : (lang==='en'?'Krishna ':'कृ. ');
  let tEndJD = findCrossing(jdRise, ((tIdx + 1) % 30) * 12, 1, tithiAngle);
  let tEndStr = tEndJD ? fmtTime((tEndJD - jdBase) * 24) : '';

  let sMoon = sidMoon(jdRise);
  let nIdx = Math.floor(sMoon / (360 / 27));
  let nEndJD = findCrossing(jdRise, ((nIdx + 1) % 27) * (360 / 27), 1, sidMoon);
  let nEndStr = nEndJD ? fmtTime((nEndJD - jdBase) * 24) : '';

  let yIdx = Math.floor(norm(sMoon + sidSun(jdRise)) / (360 / 27));
  let rIdx = Math.floor(sMoon / 30);
  let dow = new Date(y, m0, d).getDay();

  // Special Vrata auto-detection + Exact Amavasya/Pournima Start & End
  let autoVrat = '', specialTime = '';
  if(tIdx === 14){
    autoVrat = lang==='en'?'Pournima':'पौर्णिमा';
    let stJD = findCrossing(jdRise, 14 * 12, -1, tithiAngle);
    specialTime = (lang==='en'?'Pournima: ':'पौर्णिमा: ') + (stJD ? fmtTime((stJD - jdBase)*24) : '') + ' → ' + tEndStr;
  } else if(tIdx === 29){
    autoVrat = lang==='en'?'Amavasya':'अमावस्या';
    let stJD = findCrossing(jdRise, 29 * 12, -1, tithiAngle);
    specialTime = (lang==='en'?'Amavasya: ':'अमावस्या: ') + (stJD ? fmtTime((stJD - jdBase)*24) : '') + ' → ' + tEndStr;
  } else if(tIdx === 10 || tIdx === 25){
    autoVrat = lang==='en'?'Ekadashi':'एकादशी';
  } else if(tIdx === 18){
    autoVrat = lang==='en'?'Sankashti Chaturthi':'संकष्टी चतुर्थी';
  } else if(tIdx === 3){
    autoVrat = lang==='en'?'Vinayak Chaturthi':'विनायक चतुर्थी';
  } else if(tIdx === 12 || tIdx === 27){
    autoVrat = lang==='en'?'Pradosh Vrat':'प्रदोष व्रत';
  } else if(tIdx === 28){
    autoVrat = lang==='en'?'Masik Shivratri':'मासिक शिवरात्री';
  } else if(tIdx === 22){
    autoVrat = lang==='en'?'Kalashtami':'कालाष्टमी';
  }

  return {
    tIdx, paksha,
    tithiName: TITHI_NAMES[lang][tIdx],
    tithiShort: (tIdx===14||tIdx===29 ? TITHI_NAMES[lang][tIdx] : paksha + TITHI_NAMES[lang][tIdx]),
    tithiEnd: tEndStr,
    nakshatra: NAK_NAMES[lang][nIdx],
    nakEnd: nEndStr,
    yoga: YOGA_NAMES[yIdx],
    chandraRashi: RASHI_SHORT[lang][rIdx],
    sunrise: sun.rise, sunset: sun.set,
    rahuKaal: RAHU_KAAL[dow],
    autoVrat, specialTime,
    isMoonDay: (tIdx === 14 ? 'full' : (tIdx === 29 ? 'new' : ''))
  };
}

const MAJOR_FESTS_2027 = {
  '0-1':{mr:'नूतन वर्ष २०२७',hi:'नव वर्ष 2027',en:'New Year 2027',h:false},
  '0-12':{mr:'स्वामी विवेकानंद जयंती',hi:'विवेकानंद जयंती',en:'Vivekananda Jayanti',h:false},
  '0-14':{mr:'मकर संक्रांत',hi:'मकर संक्रांति',en:'Makar Sankranti',h:true},
  '0-23':{mr:'नेताजी सुभाषचंद्र जयंती',hi:'सुभाष चंद्र जयंती',en:'Subhas Chandra Jayanti',h:false},
  '0-26':{mr:'प्रजासत्ताक दिन',hi:'गणतंत्र दिवस',en:'Republic Day',h:true},
  '1-11':{mr:'वसंत पंचमी',hi:'वसंत पंचमी',en:'Vasant Panchami',h:false},
  '1-19':{mr:'छ. शिवाजी महाराज जयंती',hi:'शिवाजी महाराज जयंती',en:'Shivaji Jayanti',h:true},
  '2-6':{mr:'महाशिवरात्री',hi:'महाशिवरात्रि',en:'Mahashivratri',h:true},
  '2-21':{mr:'होळी (हुताशनी पौर्णिमा)',hi:'होलिका दहन',en:'Holika Dahan',h:false},
  '2-22':{mr:'धुलिवंदन (होळी)',hi:'होली / धुलेंडी',en:'Holi / Dhulivandan',h:true},
  '2-26':{mr:'रंगपंचमी',hi:'रंगपंचमी',en:'Rangpanchami',h:false},
  '3-7':{mr:'गुढीपाडवा (नववर्ष)',hi:'गुड़ी पड़वा / चैत्र नवरात्रि',en:'Gudi Padwa',h:true},
  '3-14':{mr:'डॉ. बाबासाहेब आंबेडकर जयंती',hi:'अंबेडकर जयंती',en:'Ambedkar Jayanti',h:true},
  '3-15':{mr:'श्री रामनवमी',hi:'श्री राम नवमी',en:'Ram Navami',h:true},
  '3-21':{mr:'हनुमान जयंती',hi:'हनुमान जयंती',en:'Hanuman Jayanti',h:false},
  '4-1':{mr:'महाराष्ट्र दिन',hi:'महाराष्ट्र दिवस',en:'Maharashtra Day',h:true},
  '4-9':{mr:'अक्षय्य तृतीया',hi:'अक्षय तृतीया',en:'Akshaya Tritiya',h:false},
  '4-20':{mr:'बुद्ध पौर्णिमा',hi:'बुद्ध पूर्णिमा',en:'Buddha Pournima',h:true},
  '5-18':{mr:'वटपौर्णिमा',hi:'वट पूर्णिमा',en:'Vat Pournima',h:false},
  '6-15':{mr:'आषाढी एकादशी',hi:'देवशयनी एकादशी',en:'Ashadhi Ekadashi',h:true},
  '6-18':{mr:'गुरुपौर्णिमा',hi:'गुरु पूर्णिमा',en:'Guru Pournima',h:false},
  '7-7':{mr:'नागपंचमी',hi:'नाग पंचमी',en:'Nag Panchami',h:false},
  '7-15':{mr:'स्वातंत्र्य दिन',hi:'स्वतंत्रता दिवस',en:'Independence Day',h:true},
  '7-17':{mr:'रक्षाबंधन / नारळी पौर्णिमा',hi:'रक्षाबंधन',en:'Raksha Bandhan',h:true},
  '7-25':{mr:'श्रीकृष्ण जन्माष्टमी',hi:'जन्माष्टमी',en:'Janmashtami',h:true},
  '7-26':{mr:'गोपाळकाला (दहीहंडी)',hi:'दही हांडी',en:'Dahi Handi',h:false},
  '8-1':{mr:'बैलपोळा / पिठोरी अमावस्या',hi:'कुशोत्पाटिनी अमावस्या',en:'Bail Pola',h:false},
  '8-3':{mr:'हरतालिका तृतीया',hi:'हरतालिका तीज',en:'Hartalika Teej',h:false},
  '8-4':{mr:'श्री गणेश चतुर्थी',hi:'गणेश चतुर्थी',en:'Ganesh Chaturthi',h:true},
  '8-14':{mr:'अनंत चतुर्दशी',hi:'अनंत चतुर्दशी',en:'Anant Chaturdashi',h:true},
  '9-1':{mr:'घटस्थापना (नवरात्र प्रारंभ)',hi:'शारदीय नवरात्रि प्रारंभ',en:'Navratri Begins',h:false},
  '9-2':{mr:'महात्मा गांधी जयंती',hi:'गांधी जयंती',en:'Gandhi Jayanti',h:true},
  '9-10':{mr:'दसरा (विजयादशमी)',hi:'दशहरा',en:'Dussehra',h:true},
  '9-15':{mr:'कोजागिरी पौर्णिमा',hi:'शरद पूर्णिमा',en:'Kojagiri Pournima',h:false},
  '9-27':{mr:'धनत्रयोदशी',hi:'धनतेरस',en:'Dhanteras',h:false},
  '9-29':{mr:'नरक चतुर्दशी / लक्ष्मीपूजन',hi:'दीपावली / लक्ष्मी पूजन',en:'Diwali Laxmi Pujan',h:true},
  '9-30':{mr:'दिवाळी पाडवा (बलिप्रतिपदा)',hi:'गोवर्धन पूजा',en:'Diwali Padwa',h:true},
  '9-31':{mr:'भाऊबीज',hi:'भाई दूज',en:'Bhai Dooj',h:true},
  '10-10':{mr:'कार्तिकी एकादशी',hi:'देवउठनी एकादशी',en:'Kartiki Ekadashi',h:true},
  '10-14':{mr:'त्रिपुरारी पौर्णिमा / गुरुनानक जयंती',hi:'कार्तिक पूर्णिमा',en:'Guru Nanak Jayanti',h:true},
  '11-13':{mr:'श्री दत्त जयंती',hi:'दत्त जयंती',en:'Datta Jayanti',h:false},
  '11-25':{mr:'ख्रिसमस (नाताळ)',hi:'क्रिसमस',en:'Christmas',h:true}
};

const DETAILED_RASHI_2027 = [
  {n:{mr:'मेष (Aries)',hi:'मेष (Aries)',en:'Aries (Mesh)'}, career:'नोकरीत पदोन्नती व नवीन जबाबदाऱ्या मिळतील. व्यवसायात एप्रिलनंतर मोठी गुंतवणूक फायदेशीर ठरेल.', finance:'वर्षाच्या मध्यापासून अडकलेले पैसे परत मिळतील. जमीन किंवा सोन्यात गुंतवणूक शुभ राहील.', health:'उत्साह उत्तम राहील, मात्र उन्हाळ्यात पित्ताचा व डोकेदुखीचा त्रास टाळण्यासाठी आहार सांभाळा.', lucky:'शुभ अंक: ९ • शुभ रंग: लाल, केशरी • उपाय: मंगळवारी हनुमान चालीसा पठण करा.'},
  {n:{mr:'वृषभ (Taurus)',hi:'वृषभ (Taurus)',en:'Taurus (Vrishabh)'}, career:'कार्यक्षेत्रात तुमचे निर्णय अचूक ठरतील. कला, शेती आणि व्यापार क्षेत्रातील लोकांना विशेष यश.', finance:'उत्पन्नाचे नवीन स्रोत निर्माण होतील. नवीन वाहन किंवा वास्तू खरेदीचे प्रबळ योग २०२७ मध्ये आहेत.', health:'आरोग्य स्थिर राहील; जोडीदारासोबतचे संबंध अधिक मधुर होतील.', lucky:'शुभ अंक: ६ • शुभ रंग: पांढरा, हिरवा • उपाय: शुक्रवारी श्री महालक्ष्मीची उपासना करा.'},
  {n:{mr:'मिथुन (Gemini)',hi:'मिथुन (Gemini)',en:'Gemini (Mithun)'}, career:'विद्यार्थी आणि स्पर्धा परीक्षा देणाऱ्यांसाठी सुवर्णकाळ. आयटी, बँकिंग व परदेश प्रवासाची संधी.', finance:'खर्चावर नियंत्रण ठेवल्यास मोठी बचत होईल. शेअर मार्केटमध्ये विचारपूर्वक गुंतवणूक करा.', health:'मानसिक ताण कमी होईल; नियमित योगासने फायदेशीर ठरतील.', lucky:'शुभ अंक: ५ • शुभ रंग: हिरवा • उपाय: बुधवारी श्री गणपतीला दूर्वा अर्पण करा.'},
  {n:{mr:'कर्क (Cancer)',hi:'कर्क (Cancer)',en:'Cancer (Kark)'}, career:'सुरुवातीला थोडे कष्ट पडतील, पण जुलैनंतर नोकरी बदलाचे व प्रगतीचे उत्तम योग येतील.', finance:'वडिलोपार्जित मालमत्तेतून लाभ संभवतो. कोणालाही मोठी रक्कम उधार देताना काळजी घ्या.', health:'कौटुंबिक वातावरण आनंदी राहील; आईच्या आरोग्याची विशेष काळजी घ्या.', lucky:'शुभ अंक: २ • शुभ रंग: पांढरा, क्रीम • उपाय: सोमवारी महादेवाला जलाभिषेक करा.'},
  {n:{mr:'सिंह (Leo)',hi:'सिंह (Leo)',en:'Leo (Simha)'}, career:'तुमच्या नेतृत्वगुणांना मोठी संधी मिळेल. सरकारी कामे व राजकीय/सामाजिक क्षेत्रात मानसन्मान वाढेल.', finance:'अचानक धनलाभाचे योग आहेत. जुनी कर्जे फेडण्यात तुम्हाला यश येईल.', health:'उत्तम आरोग्य लाभेल; रागावर नियंत्रण ठेवल्यास कौटुंबिक वाद टळतील.', lucky:'शुभ अंक: १ • शुभ रंग: सोनेरी, भगवा • उपाय: रोज सकाळी सूर्याला अर्घ्य द्या.'},
  {n:{mr:'कन्या (Virgo)',hi:'कन्या (Virgo)',en:'Virgo (Kanya)'}, career:'मेहनतीचे पूर्ण फळ मिळणारे वर्ष. भागीदारीच्या व्यवसायात पारदर्शकता ठेवल्यास दुप्पट नफा होईल.', finance:'आर्थिक नियोजन मजबूत राहील. मालमत्ता खरेदी-विक्रीतून चांगला फायदा होईल.', health:'पचनाच्या तक्रारी टाळण्यासाठी वेळेवर जेवण करा. कुटुंबासोबत धार्मिक प्रवास घडेल.', lucky:'शुभ अंक: ५ • शुभ रंग: हिरवा, निळा • उपाय: विष्णू सहस्रनाम किंवा गायत्री मंत्र जप करा.'},
  {n:{mr:'तूळ (Libra)',hi:'तूळ (Libra)',en:'Libra (Tula)'}, career:'नोकरीत वरिष्ठांकडून कौतुक होईल. नवीन स्टार्टअप किंवा व्यवसाय सुरू करण्यासाठी उत्तम काळ.', finance:'आर्थिक आवक चांगली राहील; चैनीच्या वस्तूंवर खर्च वाढण्याची शक्यता आहे.', health:'अविवाहितांचे विवाह जुळतील. आरोग्य साधारण चांगले राहील.', lucky:'शुभ अंक: ६ • शुभ रंग: गुलाबी, पांढरा • उपाय: शुक्रवारी गरजूंना अन्नदान करा.'},
  {n:{mr:'वृश्चिक (Scorpio)',hi:'वृश्चिक (Scorpio)',en:'Scorpio (Vrishchik)'}, career:'धाडसी निर्णय यशस्वी ठरतील. तांत्रिक, वैद्यकीय आणि पोलीस/संरक्षण क्षेत्रातील लोकांना विशेष यश.', finance:'गुप्त शत्रूंपासून सावध राहा; आर्थिक व्यवहार कागदोपत्री पक्के करा.', health:'रक्तदाब व थकवा जाणवू शकतो, पुरेशी झोप घ्या.', lucky:'शुभ अंक: ९ • शुभ रंग: लाल, मरून • उपाय: मंगळवारी मारुतीला शेंदूर अर्पण करा.'},
  {n:{mr:'धनु (Sagittarius)',hi:'धनु (Sagittarius)',en:'Sagittarius (Dhanu)'}, career:'गुरूच्या कृपेने नशिबाची उत्तम साथ मिळेल. उच्च शिक्षण व परदेशातील नोकरीचे स्वप्न पूर्ण होईल.', finance:'बचत व गुंतवणुकीतून चांगला परतावा मिळेल. धार्मिक कार्यात पैसा खर्च होईल.', health:'घरात मंगलकार्य ठरेल. आरोग्य उत्तम व मन प्रसन्न राहील.', lucky:'शुभ अंक: ३ • शुभ रंग: पिवळा • उपाय: गुरुवारी दत्तगुरूंची उपासना करा.'},
  {n:{mr:'मकर (Capricorn)',hi:'मकर (Capricorn)',en:'Capricorn (Makar)'}, career:'शनिच्या पाठबळाने रखडलेली कामे मार्गी लागतील. लोखंड, बांधकाम व शेती व्यवसायात मोठी वाढ.', finance:'स्थिर उत्पन्न वाढेल. दीर्घकालीन गुंतवणूक (FD/जमीन) फायदेशीर ठरेल.', health:'गुडघेदुखी किंवा सांधेदुखीकडे दुर्लक्ष करू नका; नियमित व्यायाम करा.', lucky:'शुभ अंक: ८ • शुभ रंग: निळा, काळा • उपाय: शनिवारी शनिमंदिरात तिळाचे तेल अर्पण करा.'},
  {n:{mr:'कुंभ (Aquarius)',hi:'कुंभ (Aquarius)',en:'Aquarius (Kumbh)'}, career:'नवीन ओळखी व नेटवर्किंगमुळे मोठ्या संधी मिळतील. डिजिटल, टेक आणि क्रिएटिव्ह क्षेत्रात घवघवीत यश.', finance:'उत्पन्न वाढेल, पण वर्षाच्या सुरुवातीला अनपेक्षित खर्च येऊ शकतो.', health:'कौटुंबिक जबाबदाऱ्या पार पाडाल. प्रवासात आरोग्याची काळजी घ्या.', lucky:'शुभ अंक: ८ • शुभ रंग: आकाशी, निळा • उपाय: शनिवारी गरीबांना काळे तीळ किंवा अन्न दान करा.'},
  {n:{mr:'मीन (Pisces)',hi:'मीन (Pisces)',en:'Pisces (Meen)'}, career:'कार्यक्षेत्रात तुमची प्रतिमा उंचावेल. शिक्षण, समुपदेशन आणि व्यवसायात नवीन टप्पे गाठाल.', finance:'आर्थिक सुबत्ता लाभेल. घराचे नूतनीकरण किंवा नवीन वास्तूचा योग आहे.', health:'मनःशांती लाभेल; आध्यात्मिक आवड वाढेल.', lucky:'शुभ अंक: ३ • शुभ रंग: पिवळा, सोनेरी • उपाय: गुरुवारी केळीच्या झाडाची पूजा करा.'}
];
