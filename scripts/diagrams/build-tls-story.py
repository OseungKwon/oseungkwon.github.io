"""Build the article's responsive diagrams and standalone stack-diagram HTML.
Run: python3 scripts/diagrams/build-tls-story.py
Icons: official Lucide pictograms; provenance in icons/manifest.json.
"""
from pathlib import Path
from html import escape as esc
import json, re, subprocess

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'src/components/demos/tls-story'
SKILL = Path.home() / '.codex/skills/stack-diagram'

# Titles and captions are shared between the article and the standalone view.
SCENES = {
    'intercept': ('주문서를 가로챈 배달부', '도착한 유리 상자는 보석상이 보낸 물건이 아닙니다.'),
    'copied-key': ('열쇠까지 복사한 배달부', '상자를 잠갔지만, 중간의 사기꾼도 열쇠를 가졌습니다.'),
    'agreement': ('비밀 색은 보내지 않습니다', '교환하는 것은 혼합색입니다. 두 사람은 각자 보관한 색을 받은 혼합색에 더해 같은 비밀을 만듭니다.'),
    'mitm': ('비밀 대화가 둘로 나뉘었습니다', '암호를 깨지 않고, 양쪽의 대화 상대가 되었습니다.'),
    'substituted-key': ('서명과 검증 도구를 함께 바꿨습니다', '검증에 성공해도, 누구의 키인지 확인한 것은 아닙니다.'),
    'issuance': ('구청이 주소와 공개 키를 묶습니다', '인증서에는 공개 키가 들어가며, 서버 개인 키는 전달하지 않습니다.'),
    'chain': ('이미 신뢰하는 곳에서 출발합니다', '브라우저는 신뢰하는 루트까지 이어지는 서명을 검증합니다.'),
    'wrong-address': ('서명은 유효하지만 주소가 다릅니다', '진짜 CA의 인증서도 다른 가게를 사칭하는 데 쓸 수 없습니다.'),
    'proof': ('복사한 인증서로는 서명할 수 없습니다', '현재 대화의 서명에는 보석상의 서버 개인 키가 필요합니다.'),
    'secure': ('상대를 확인한 뒤 주문서를 보냅니다', '주문서는 인증한 상대와 주고받고, 변조되면 거부합니다.'),
    'architecture': ('TLS 1.3 전체 구조도', 'TCP 위에서 ECDHE와 서버 인증서를 사용하는 최초 TLS 1.3 연결을 기준으로 합니다.'),
}


def icon(name):
    raw = (ASSETS/'icons'/f'{name}.svg').read_text()
    raw = re.sub(r'<\?xml.*?\?>|<!--.*?-->', '', raw, flags=re.S)
    raw = re.sub(r'<svg\b[^>]*>', lambda m: re.sub(r'\s(width|height)="[^"]*"', '', m[0]), raw, count=1)
    raw = raw.replace('stroke="#3d4660"', 'stroke="currentColor"')
    raw = '\n'.join(line.rstrip() for line in raw.splitlines())
    return re.sub(r'<svg\b', '<svg x="-17" y="9" width="34" height="34"', raw, count=1)

class Diagram:
    width = 440

    def __init__(self, key, height, title, caption):
        self.height = height
        self.marker = f'tls-{key}-arrow'
        description = f'{title}. {caption}'
        self.parts = [
            f'<svg class="tls-svg" viewBox="0 0 {self.width} {height}" role="img" '
            f'aria-label="{esc(description, quote=True)}" xmlns="http://www.w3.org/2000/svg">',
            f'<defs><marker id="{self.marker}" viewBox="0 0 10 10" refX="9" refY="5" '
            'markerWidth="7" markerHeight="7" orient="auto">'
            '<path d="M1 1 L9 5 L1 9" fill="none" stroke="context-stroke" stroke-width="1.5"/>'
            '</marker></defs>',
        ]

    def label(self, x, y, value, style='name'):
        self.parts.append(
            f'<text class="tls-{style}" x="{x}" y="{y}" text-anchor="middle">{esc(value)}</text>'
        )

    def path(self, route, tone='primary', arrow=True):
        arrowhead = f' marker-end="url(#{self.marker})"' if arrow else ''
        self.parts.append(f'<path class="tls-edge tls-{tone}" d="{route}"{arrowhead}/>')

    def cross(self, x, y):
        self.path(f'M{x-5} {y-5} l10 10 m0 -10 l-10 10', 'warning', arrow=False)

    def card(self, x, y, width, title, detail='', pictogram=None, tone='plain'):
        height = 50 if detail else 36
        left = x - width / 2
        self.parts.append(
            f'<rect class="tls-card tls-{tone}" x="{left}" y="{y}" width="{width}" '
            f'height="{height}" rx="8"/>'
        )
        if pictogram:
            self.parts.append(
                f'<g class="tls-icon tls-{tone}" transform="translate({left+18} {y+4}) scale(.68)">'
                f'{icon(pictogram)}</g>'
            )
        label_x = x + 14 if pictogram else x
        self.label(label_x, y + (20 if detail else 23), title)
        if detail:
            self.label(label_x, y + 38, detail, 'detail')

    def lanes(self, *actors):
        for x, pictogram, title in actors:
            self.path(f'M{x} 58 V{self.height-16}', 'muted', arrow=False)
            self.card(x, 12, 114, title, pictogram=pictogram,
                      tone='warning' if pictogram == 'attacker' else 'plain')

    def message(self, start, end, y, value, tone='primary'):
        direction = 1 if end > start else -1
        self.path(f'M{start + 3 * direction} {y} H{end - 4 * direction}', tone)
        self.label((start + end) / 2, y - 8, value, f'message tls-{tone}')

    def finish(self):
        return '\n'.join([*self.parts, '</svg>'])


ROBIN = (62, 'robin', '로빈')
FRAUD = (220, 'attacker', '사기꾼')
SHOP = (378, 'shop', '왕실 보석상')
CA = (378, 'ca', '구청 · CA')


def intercept(d):
    d.lanes(ROBIN, FRAUD, SHOP)
    d.message(62, 220, 93, '주문서')
    d.path('M225 93 H342', 'muted', arrow=False)
    d.cross(349, 93)
    d.label(300, 85, '전달 중단', 'message tls-muted')
    d.message(220, 62, 151, '보석상인 척 답장', 'warning')
    d.message(220, 62, 205, '유리가 든 상자', 'warning')


def copied_key(d):
    d.lanes(ROBIN, SHOP)
    d.message(62, 378, 85, '봉투 속 열쇠는 보석상에 도착')
    d.path('M220 88 V123', 'warning')
    d.card(220, 129, 172, '사기꾼이 열쇠 복사', '원래 봉투는 그대로 전달', 'key', 'warning')
    d.message(62, 378, 221, '잠긴 주문서')
    d.path('M148 217 V190 H180 V183', 'warning')
    d.label(220, 246, '복사한 열쇠로 열 수 있음', 'message tls-warning')


def agreement(d):
    d.label(220, 24, '1. 공통 색을 정하고 각자 비밀 색을 고릅니다', 'name')
    d.card(220, 37, 206, '둘 다 쓰는 공개 색 · 노랑')
    d.card(107, 87, 188, '로빈', '빨강은 로빈만 보관', 'robin')
    d.card(333, 87, 188, '왕실 보석상', '파랑은 보석상만 보관', 'shop')

    d.label(220, 166, '2. 노랑에 자기 색을 섞어 서로 보냅니다', 'name')
    d.message(62, 378, 213, '로빈이 보냄 · 노랑 + 빨강')
    d.message(378, 62, 257, '보석상이 보냄 · 노랑 + 파랑')
    d.label(220, 281, '배달부가 보는 것 · 노랑과 두 혼합색', 'detail')

    d.label(220, 321, '3. 받은 혼합색에 자기 비밀 색을 더합니다', 'name')
    d.card(107, 339, 188, '로빈이 받은 색', '노랑 + 파랑')
    d.card(333, 339, 188, '보석상이 받은 색', '노랑 + 빨강')
    d.path('M107 394 V436', 'secondary')
    d.path('M333 394 V436', 'secondary')
    d.label(154, 419, '+ 내 빨강', 'message tls-secondary')
    d.label(286, 419, '+ 내 파랑', 'message tls-secondary')
    d.card(107, 442, 188, '로빈이 만든 비밀', '노랑 + 파랑 + 빨강', 'key')
    d.card(333, 442, 188, '보석상이 만든 비밀', '노랑 + 빨강 + 파랑', 'key')
    d.label(220, 518, '두 조합은 같습니다', 'name')


def mitm(d):
    d.lanes(ROBIN, FRAUD, SHOP)
    d.message(62, 220, 86, '로빈의 혼합색')
    d.message(220, 62, 122, '가짜 보석상의 색', 'warning')
    d.message(220, 378, 158, '가짜 로빈의 색', 'warning')
    d.message(378, 220, 194, '보석상의 혼합색')
    d.parts.append('<rect class="tls-card tls-warning" x="22" y="222" width="396" height="76" rx="8"/>')
    d.label(220, 245, '사기꾼은 두 키를 모두 보유', 'name')
    d.message(62, 220, 279, '키 A로 보낸 주문', 'warning')
    d.message(220, 378, 279, '키 B로 다시 전송', 'warning')


def substituted_key(d):
    d.lanes(ROBIN, FRAUD, SHOP)
    d.message(378, 220, 91, '진짜 공개 키·서명')
    d.path('M214 91 H157', 'muted', arrow=False)
    d.cross(150, 91)
    d.label(178, 82, '중단', 'message tls-muted')
    d.message(220, 62, 150, '사기꾼의 공개 키', 'warning')
    d.message(220, 62, 198, '사기꾼의 서명', 'warning')
    d.card(117, 219, 208, '받은 키로 서명 검증 통과', '그 키의 주인은 사기꾼', tone='warning')


def issuance(d):
    d.lanes((62, 'shop', '왕실 보석상'), CA)
    d.message(62, 378, 91, '가게 주소와 도장 확인 도구 제출')
    d.message(378, 62, 133, '가게 문에 지정 문구를 붙여 달라고 요청')
    d.message(62, 378, 175, '보석길 12번지 가게 문에 문구 게시')
    d.card(325, 195, 194, 'CA가 개인 키로 서명', '주소·서버 공개 키·유효 기간', 'stamp')
    d.message(378, 62, 275, '서버 인증서 발급')
    d.label(220, 304, '서버 개인 키는 보석상이 보관', 'detail')


def chain(d):
    d.parts.append('<rect class="tls-card tls-plain" x="16" y="12" width="258" height="308" rx="10"/>')
    d.label(145, 39, '브라우저의 검증 경로', 'detail')
    d.card(145, 52, 216, '루트 CA', '신뢰 저장소에 등록', 'ca')
    d.card(145, 151, 216, '중간 CA', '루트가 발급 권한을 인증', 'stamp')
    d.card(145, 249, 216, '서버 인증서', '중간 CA가 서명', 'certificate')
    d.path('M145 106 V145')
    d.path('M145 205 V243')
    d.label(199, 131, '루트 공개 키', 'message tls-primary')
    d.label(199, 229, '중간 CA 공개 키', 'message tls-primary')
    d.card(352, 52, 138, '가짜 루트', '신뢰 목록에 없음', 'attacker', 'warning')
    d.card(352, 175, 138, '왕실 보석상', '인증서 제공', 'shop')
    d.path('M350 231 V275 H258', 'secondary')
    d.label(347, 258, '서버·중간 인증서', 'message tls-secondary')


def wrong_address(d):
    d.card(110, 18, 183, '로빈이 찾는 주소', '보석길 12번지', 'robin')
    d.card(330, 18, 183, '증명서에 적힌 주소', '보석길 14번지', 'certificate')
    d.path('M110 73 V101 H177 V121', 'secondary')
    d.path('M330 73 V101 H263 V121', 'secondary')
    d.card(220, 127, 228, '브라우저가 두 이름을 비교', 'CA 서명은 유효')
    d.path('M220 182 V205', 'warning')
    d.card(220, 211, 216, '주소 불일치 · 접속 거부', pictogram='lock', tone='warning')


def proof(d):
    d.lanes((62, 'robin', '브라우저'), (378, 'attacker', '사기꾼'))
    d.message(378, 62, 91, '복사한 진짜 서버 인증서')
    d.message(62, 378, 145, '이번 대화에 대한 서명 요청')
    d.card(331, 166, 185, '서버 개인 키 없음', '공개 키가 든 인증서는 보유', 'key', 'warning')
    d.path('M378 247 H145', 'muted', arrow=False)
    d.cross(135, 247)
    d.label(255, 237, '유효한 서명을 보낼 수 없음', 'message tls-warning')
    d.card(117, 267, 182, '접속 중단', pictogram='lock', tone='warning')


def secure(d):
    d.lanes(ROBIN, SHOP)
    d.message(62, 378, 79, 'ClientHello · 키 합의 공개 값')
    d.message(378, 62, 118, 'ServerHello · 키 합의 공개 값')
    d.parts.append('<rect class="tls-card tls-zone" x="20" y="142" width="400" height="144" rx="8"/>')
    d.label(220, 165, '핸드셰이크용 키로 보호', 'detail')
    d.message(378, 62, 198, '인증서 · 이번 대화의 서명 · Finished')
    d.label(220, 222, '브라우저가 인증서와 서명 검증', 'detail')
    d.message(62, 378, 261, '브라우저의 Finished')
    d.label(220, 313, '통신용 키로 보호', 'detail')
    d.message(62, 378, 349, '암호화된 주문서')
    d.message(378, 62, 391, '암호화된 주문 응답')


def architecture(d):
    # Infrastructure boundaries group components by where keys and trust are kept.
    for x, y, width, height in [(8, 12, 424, 128), (8, 197, 199, 295), (233, 197, 199, 295)]:
        d.parts.append(
            f'<rect class="tls-arch-boundary" x="{x}" y="{y}" width="{width}" height="{height}"/>'
        )

    def group_label(x, y, title):
        d.parts.append(f'<text class="tls-name" x="{x}" y="{y}">{esc(title)}</text>')

    group_label(20, 36, '공개 키 인프라 · Web PKI')
    d.card(109, 65, 168, '루트 CA', '중간 CA 인증서에 서명', 'ca')
    d.card(331, 65, 168, '중간 CA', '도메인 검증 · 인증서 발급', 'stamp')
    d.path('M198 90 H242', 'secondary')

    group_label(20, 222, '클라이언트 환경')
    group_label(245, 222, '서버 환경')
    d.card(107, 239, 173, '신뢰 저장소', '신뢰하는 루트 인증서', 'certificate')
    d.card(332, 239, 173, '서버 인증서 체인', '서버·중간 CA 인증서', 'certificate')
    d.card(107, 335, 173, '브라우저 TLS', '체인 · SAN · 서명 검증', 'browser')
    d.card(332, 335, 173, '서버 TLS 종단점', 'CertificateVerify 서명', 'server')
    d.card(332, 424, 173, '서버 개인 키', '서명에 사용 · 서버에 보관', 'key')

    # Provisioning travels between environments. Internal dependencies stay solid.
    d.path('M109 120 V153 H179 V233', 'provision')
    d.path('M331 120 V153 H403 V233', 'provision')
    d.label(107, 177, '루트 신뢰 설정 배포', 'message tls-secondary')
    d.label(332, 177, '발급된 인증서 설치', 'message tls-secondary')
    d.path('M107 294 V329', 'secondary')
    d.path('M332 294 V329', 'secondary')
    d.path('M332 419 V391', 'secondary')

    # Both traffic directions connect the same TLS endpoints through one channel.
    d.path('M107 391 V553 H141', 'primary', arrow=False)
    d.path('M299 553 H424 V360 H419', 'primary', arrow=False)
    d.card(220, 519, 148, 'TLS 연결', 'TCP 위의 보호 채널', 'lock')
    d.label(220, 599, '핸드셰이크 · ECDHE + HKDF', 'detail')
    d.label(220, 623, 'HTTP 요청·응답 · 방향별 키와 AEAD', 'detail')

    d.path('M39 676 H66', 'provision', arrow=False)
    d.label(131, 681, '접속 전 배치', 'detail')
    d.path('M238 676 H265', 'primary', arrow=False)
    d.label(334, 681, '실제 TLS 연결', 'detail')


LAYOUTS = {
    'intercept': (230, intercept),
    'copied-key': (263, copied_key),
    'agreement': (534, agreement),
    'mitm': (315, mitm),
    'substituted-key': (286, substituted_key),
    'issuance': (321, issuance),
    'chain': (332, chain),
    'wrong-address': (262, wrong_address),
    'proof': (322, proof),
    'secure': (417, secure),
    'architecture': (704, architecture),
}


def diagram(key, title, caption):
    height, render = LAYOUTS[key]
    drawing = Diagram(key, height, title, caption)
    render(drawing)
    return drawing.finish()

CSS='''
.tls-story { --tls-paper:var(--color-bg-primary,#fff); --tls-ink:var(--color-text-primary,#171a20); --tls-muted:var(--color-text-secondary,#626975); --tls-blue:var(--color-accent-500,#006fff); --tls-rule:color-mix(in srgb,var(--tls-muted) 24%,transparent); --tls-grid:color-mix(in srgb,var(--tls-muted) 6%,transparent); --tls-warning:#b33838; color:var(--tls-ink); font-family:var(--font-sans,system-ui,sans-serif); }
.dark .tls-story,[data-theme="dark"] .tls-story { --tls-paper:var(--color-bg-primary,#151820); --tls-ink:var(--color-text-primary,#eef0f4); --tls-muted:var(--color-text-secondary,#b2b8c1); --tls-blue:var(--color-accent-400,#6ba8ff); --tls-warning:#ee9292; }
.tls-stage { background-color:var(--tls-paper); background-image:linear-gradient(var(--tls-grid) 1px,transparent 1px),linear-gradient(90deg,var(--tls-grid) 1px,transparent 1px); background-size:24px 24px; }
.tls-svg { display:block; width:100%; max-width:620px; height:auto; margin-inline:auto; font-family:inherit; }
.tls-arch-boundary { fill:color-mix(in srgb,var(--tls-muted) 4%,var(--tls-paper)); stroke:var(--tls-muted); stroke-width:1; }
.tls-edge.tls-provision { stroke:var(--tls-muted); stroke-dasharray:5 4; }
.tls-card { fill:var(--tls-paper); stroke:var(--tls-rule); }
.tls-card.tls-zone { fill:color-mix(in srgb,var(--tls-blue) 5%,var(--tls-paper)); stroke:var(--tls-blue); stroke-dasharray:4 4; }
.tls-card.tls-warning { stroke:var(--tls-warning); }
.tls-icon { color:var(--tls-ink); }
.tls-icon.tls-warning { color:var(--tls-warning); }
.tls-name { fill:var(--tls-ink); font-size:15px; font-weight:650; }
.tls-detail { fill:var(--tls-muted); font-size:13px; }
.tls-edge { fill:none; stroke:var(--tls-blue); stroke-width:1.6; }
.tls-edge.tls-secondary { stroke:var(--tls-muted); }
.tls-edge.tls-muted { stroke:var(--tls-rule); stroke-dasharray:4 4; }
.tls-edge.tls-warning { stroke:var(--tls-warning); }
.tls-message { fill:var(--tls-blue); font-size:14px; font-weight:600; paint-order:stroke; stroke:var(--tls-paper); stroke-width:5px; stroke-linejoin:round; }
.tls-message.tls-muted,.tls-message.tls-secondary { fill:var(--tls-muted); }
.tls-message.tls-warning { fill:var(--tls-warning); }
'''
(ASSETS/'diagram.css').write_text(CSS)
data = {
    key: {'title': title, 'caption': caption, 'svg': diagram(key, title, caption)}
    for key, (title, caption) in SCENES.items()
}
(ASSETS/'scenes.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
# The standalone HTML is the export source: same SVG markup and CSS as the article.
template=(SKILL/'assets/template.html').read_text()
head=template.split('<body>')[0].replace('lang="en"','lang="ko"').replace('<!-- TITLE -->','로빈과 왕실 보석상 — TLS 상황 그림')
head=head.replace('</head>',f'<style>{CSS}\n.page {{ max-width:800px; }} .canvas {{ width:100%;height:auto;background:none;border:0; }} .scene {{margin:48px 0;}} .scene p {{margin-top:12px;font-size:14px;line-height:1.7;}} .scene h2 {{margin-bottom:12px;font-size:18px;}} </style></head>')
body='<body><main class="page"><h1>로빈과 왕실 보석상</h1><p>TLS 이야기의 상황별 전달 경로</p>'
for key,d in data.items():
    body+=f'<section class="scene" id="{key}"><h2>{esc(d["title"])}</h2><div class="canvas tls-story"><div class="tls-stage">{d["svg"]}</div></div><p>{esc(d["caption"])}</p></section>'
body+='<footer class="foot">icons: Lucide / stack-diagram generic · <a href="https://github.com/caru-ini/stack-diagram">made with stack-diagram</a></footer></main></body></html>'
draft=Path('/tmp/tls-story-draft.html'); draft.write_text(head+body)
subprocess.run(['python3',str(SKILL/'scripts/build.py'),str(draft),str(ASSETS/'icons'),str(ROOT/'public/diagrams/tls-story.html'),'--fonts',str(SKILL/'assets/fonts')],check=True)
print(f'Built {len(data)} scenes with responsive layouts.')
