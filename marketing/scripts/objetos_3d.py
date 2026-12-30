#!/usr/bin/env python3
"""Modela e renderiza (Blender/bpy, Cycles) objetos 3D realistas com fundo transparente para os vídeos.

Uso: python3 marketing/scripts/objetos_3d.py <pasta_saida> [nome ...] [--giro=36]
(--giro: gira o objeto e salva <nome>_giro/000.png... para o objeto girar de verdade no vídeo)
Objetos: sirene, pino, cartao, caixa, calendario, balao, porta
Cada um vira <nome>.png (RGBA, ~900 px), pronto para o render_institucional_v3.py (pasta videos/objetos).
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

TAM = 900


def limpar():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cena = bpy.context.scene
    cena.render.engine = 'CYCLES'
    cena.cycles.device = 'CPU'
    cena.cycles.samples = 96
    cena.cycles.use_denoising = True
    cena.render.film_transparent = True
    cena.render.resolution_x = TAM
    cena.render.resolution_y = TAM
    cena.render.image_settings.file_format = 'PNG'
    cena.render.image_settings.color_mode = 'RGBA'
    cena.view_settings.view_transform = 'Standard'
    cena.view_settings.look = 'Medium High Contrast'
    mundo = bpy.data.worlds.new('mundo')
    cena.world = mundo
    mundo.use_nodes = True
    bg = mundo.node_tree.nodes['Background']
    bg.inputs[0].default_value = (0.9, 0.9, 0.92, 1)
    bg.inputs[1].default_value = 0.3
    return cena


def mat(nome, cor, metal=0.0, rug=0.35, emis=None, forca=0.0, transm=0.0, coat=0.0):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = cor + (1,)
    p.inputs['Metallic'].default_value = metal
    p.inputs['Roughness'].default_value = rug
    if transm:
        p.inputs['Transmission Weight'].default_value = transm
        p.inputs['IOR'].default_value = 1.45
    if coat:
        p.inputs['Coat Weight'].default_value = coat
    if emis:
        p.inputs['Emission Color'].default_value = emis + (1,)
        p.inputs['Emission Strength'].default_value = forca
    return m


def mat_papelao():
    m = bpy.data.materials.new('papelao')
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    ru = nt.nodes.new('ShaderNodeTexNoise')
    ru.inputs['Scale'].default_value = 60
    ru.inputs['Detail'].default_value = 8
    rampa = nt.nodes.new('ShaderNodeValToRGB')
    rampa.color_ramp.elements[0].color = (0.42, 0.27, 0.13, 1)
    rampa.color_ramp.elements[1].color = (0.62, 0.43, 0.24, 1)
    nt.links.new(ru.outputs['Fac'], rampa.inputs['Fac'])
    nt.links.new(rampa.outputs['Color'], p.inputs['Base Color'])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.08
    nt.links.new(ru.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], p.inputs['Normal'])
    p.inputs['Roughness'].default_value = 0.85
    return m


def aplicar(ob, m):
    ob.data.materials.clear()
    ob.data.materials.append(m)
    return ob


def suave(ob, bisel=0.0, seg=3):
    if bisel:
        md = ob.modifiers.new('bisel', 'BEVEL')
        md.width = bisel
        md.segments = seg
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth()
    except RuntimeError:
        pass
    ob.select_set(False)
    return ob


def cilindro(r, h, z, seg=96, **kw):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=(0, 0, z + h / 2), vertices=seg, **kw)
    return bpy.context.object


def caixa_(sx, sy, sz, loc, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.object
    ob.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(scale=True)
    return ob


def texto(txt, tam, loc, rot, m, prof=0.01, alin='CENTER', fonte=None):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    ob = bpy.context.object
    ob.data.body = txt
    ob.data.size = tam
    ob.data.extrude = prof
    ob.data.align_x = alin
    ob.data.align_y = 'CENTER'
    if fonte and os.path.exists(fonte):
        ob.data.font = bpy.data.fonts.load(fonte)
    ob.data.materials.append(m)
    return ob


def luzes_e_camera(alvo=(0, 0, 0.5), dist=4.2, alt=1.2, lente=100, az=-28):
    cena = bpy.context.scene
    a = math.radians(az)
    pos = Vector((math.sin(a) * dist, -math.cos(a) * dist, alvo[2] + alt))
    bpy.ops.object.camera_add(location=pos)
    cam = bpy.context.object
    cam.data.lens = lente
    d = Vector(alvo) - pos
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cena.camera = cam
    for loc, en, tam in (((-3, -3, 4), 900, 3), ((3.5, -1.5, 2.5), 450, 2.5), ((0.5, 3.5, 3.5), 700, 2)):
        bpy.ops.object.light_add(type='AREA', location=loc)
        lz = bpy.context.object
        lz.data.energy = en
        lz.data.size = tam
        lz.rotation_euler = (Vector(alvo) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


FONTE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fontes', 'Anton-Regular.ttf')


def sirene():
    preto = mat('base', (0.02, 0.02, 0.02), rug=0.3, coat=0.6)
    cromo = mat('cromo', (0.9, 0.9, 0.92), metal=1, rug=0.12)
    vidro = mat('vidro', (0.75, 0.0, 0.0), rug=0.1, transm=0.6, emis=(1, 0.02, 0.0), forca=0.5, coat=1.0)
    nucleo = mat('nucleo', (1, 0.2, 0.1), emis=(1, 0.08, 0.02), forca=12)
    suave(aplicar(cilindro(0.62, 0.28, 0), preto), 0.04)
    suave(aplicar(cilindro(0.56, 0.06, 0.28), cromo), 0.015)
    domo = cilindro(0.48, 0.62, 0.34)
    aplicar(domo, vidro)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.object.mode_set(mode='OBJECT')
    # tampa arredondada
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.48, location=(0, 0, 0.96), segments=96, ring_count=48)
    topo = bpy.context.object
    topo.scale = (1, 1, 0.55)
    suave(aplicar(topo, vidro))
    suave(domo, 0.02)
    # refletor interno (aletas espelhadas) e lâmpada
    suave(aplicar(cilindro(0.08, 0.5, 0.38, seg=32), nucleo))
    for k in range(2):
        ob = caixa_(0.02, 0.6, 0.5, (0, 0, 0.66), rot=(0, 0, math.radians(90 * k + 20)))
        aplicar(ob, cromo)
    luzes_e_camera(alvo=(0, 0, 0.62), dist=4.6, alt=1.0)
    bpy.ops.object.light_add(type='POINT', location=(0, 0, 0.7))
    l_ = bpy.context.object
    l_.data.energy = 12
    l_.data.color = (1, 0.1, 0.05)


def pino():
    verm = mat('verm', (0.85, 0.03, 0.04), rug=0.18, coat=1.0)
    branco = mat('branco', (0.95, 0.95, 0.95), rug=0.3)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.55, location=(0, 0, 1.25), segments=96, ring_count=48)
    esf = suave(aplicar(bpy.context.object, verm))
    bpy.ops.mesh.primitive_cone_add(radius1=0.47, radius2=0.0, depth=1.0, location=(0, 0, 0.62), vertices=96,
                                    rotation=(math.pi, 0, 0))
    cone = suave(aplicar(bpy.context.object, verm))
    md = esf.modifiers.new('uniao', 'BOOLEAN')
    md.operation = 'UNION'
    md.object = cone
    bpy.context.view_layer.objects.active = esf
    bpy.ops.object.modifier_apply(modifier='uniao')
    bpy.data.objects.remove(cone)
    # furo branco na frente
    bpy.ops.mesh.primitive_cylinder_add(radius=0.22, depth=0.2, location=(0, -0.47, 1.3),
                                        rotation=(math.pi / 2, 0, 0), vertices=64)
    suave(aplicar(bpy.context.object, branco), 0.03)
    luzes_e_camera(alvo=(0, 0, 0.95), dist=5.2, alt=0.5, az=0)


def cartao():
    ouro = mat('ouro', (0.03, 0.05, 0.11), metal=0.3, rug=0.3, coat=0.8)
    chip = mat('chip', (0.95, 0.72, 0.3), metal=1, rug=0.25)
    preto = mat('tarja', (0.05, 0.05, 0.05), rug=0.4)
    nota = mat('nota', (0.18, 0.42, 0.24), rug=0.7)
    faixa = mat('faixa', (0.92, 0.9, 0.8), rug=0.6)
    grupo = []
    for k in range(4):  # maço de notas genéricas (sem desenho de moeda real)
        ob = caixa_(1.7, 0.8, 0.012, (0.35, 0.25 - k * 0.02, 0.02 + k * 0.014), rot=(0, 0, math.radians(-8 + k * 4)))
        grupo.append(suave(aplicar(ob, nota), 0.004))
    suave(aplicar(caixa_(0.3, 0.84, 0.07, (0.35, 0.2, 0.06)), faixa), 0.01)
    c = caixa_(1.7, 1.07, 0.03, (-0.15, -0.35, 0.62), rot=(math.radians(78), 0, math.radians(-12)))
    suave(aplicar(c, ouro), 0.06, 6)
    for zz in (0.02, -0.02):
        ch = caixa_(0.26, 0.2, 0.012, (0, 0, 0))
        aplicar(ch, chip)
        ch.parent = c
        ch.location = (-0.45, 0.12, zz)
        for k in range(4):
            dg = caixa_(0.16, 0.06, 0.006, (0, 0, 0))
            aplicar(dg, chip)
            dg.parent = c
            dg.location = (-0.5 + k * 0.22, -0.18, zz)
    tj = caixa_(1.2, 0.07, 0.005, (0, 0, 0))
    aplicar(tj, preto)
    tj.parent = c
    tj.location = (-0.1, -0.25, 0.017)
    texto('CRÉDITO', 0.13, (0, 0, 0), (0, 0, 0), mat('tx', (0.95, 0.72, 0.3), metal=1, rug=0.3), prof=0.004, fonte=FONTE).parent = c
    bpy.data.objects['Text'].location = (0.38, -0.36, 0.017)
    luzes_e_camera(alvo=(0, -0.1, 0.45), dist=6.5, alt=1.4, az=-10)


def caixa():
    pap = mat_papelao()
    fita = mat('fita', (0.72, 0.58, 0.36), rug=0.25, coat=0.5)
    b = caixa_(1.3, 1.0, 0.95, (0, 0, 0.475))
    suave(aplicar(b, pap), 0.012)
    suave(aplicar(caixa_(0.24, 1.012, 0.012, (0, 0, 0.952)), fita))
    suave(aplicar(caixa_(0.24, 0.012, 0.4, (0, -0.506, 0.76)), fita))
    suave(aplicar(caixa_(0.24, 0.012, 0.4, (0, 0.506, 0.76)), fita))
    # vinco da tampa
    suave(aplicar(caixa_(1.31, 0.006, 0.006, (0, 0, 0.955)), mat('vinco', (0.3, 0.2, 0.1))))
    # símbolo "frágil/este lado" simples
    seta = mat('seta', (0.12, 0.08, 0.05), rug=0.8)
    for dx in (-0.12, 0.12):
        aplicar(caixa_(0.05, 0.004, 0.18, (0.35 + dx, -0.502, 0.45)), seta)
    luzes_e_camera(alvo=(0, 0, 0.45), dist=4.8, alt=1.6, az=-35)


def calendario():
    verm = mat('verm', (0.82, 0.04, 0.05), rug=0.3, coat=0.5)
    papel = mat('papel', (0.97, 0.97, 0.96), rug=0.6)
    preto = mat('preto', (0.04, 0.04, 0.04), rug=0.3)
    aro = mat('aro', (0.75, 0.75, 0.78), metal=1, rug=0.2)
    inc = math.radians(-14)
    base = caixa_(1.3, 0.04, 1.35, (0, 0.18, 0.66), rot=(inc, 0, 0))
    aplicar(base, preto)
    pagina = caixa_(1.2, 0.03, 1.05, (0, 0.1, 0.55), rot=(inc, 0, 0))
    suave(aplicar(pagina, papel), 0.01)
    topo = caixa_(1.2, 0.035, 0.3, (0, 0.135, 1.16), rot=(inc, 0, 0))
    suave(aplicar(topo, verm), 0.015)
    for k in range(7):
        x = -0.48 + k * 0.16
        bpy.ops.mesh.primitive_torus_add(major_radius=0.06, minor_radius=0.012, location=(x, 0.15, 1.33),
                                         rotation=(0, math.pi / 2, 0))
        aplicar(bpy.context.object, aro)
    branco = mat('branco_t', (1, 1, 1), rug=0.4)
    rot = (math.pi / 2 + inc, 0, 0)
    texto('DEZ', 0.2, (0, 0.085, 1.16), rot, branco, prof=0.008, fonte=FONTE)
    texto('14', 0.72, (0, 0.06, 0.52), rot, verm, prof=0.01, fonte=FONTE)
    texto('SEGUNDA', 0.13, (0, 0.025, 0.16), rot, preto, prof=0.005, fonte=FONTE)
    luzes_e_camera(alvo=(0, 0, 0.7), dist=5.0, alt=0.55, az=-8)


def balao():
    amar = mat('amar', (1.0, 0.78, 0.02), rug=0.16, coat=1.0)
    preto = mat('pontos', (0.05, 0.05, 0.05), rug=0.3)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.8, location=(0, 0, 0.9), segments=96, ring_count=48)
    b = bpy.context.object
    b.scale = (1.25, 0.42, 0.85)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.mesh.primitive_cone_add(radius1=0.22, radius2=0.0, depth=0.55, location=(-0.55, 0, 0.18),
                                    rotation=(0, math.radians(200), 0), vertices=48)
    cone = bpy.context.object
    md = b.modifiers.new('u', 'BOOLEAN')
    md.operation = 'UNION'
    md.object = cone
    bpy.context.view_layer.objects.active = b
    bpy.ops.object.modifier_apply(modifier='u')
    bpy.data.objects.remove(cone)
    suave(aplicar(b, amar))
    sub = b.modifiers.new('s', 'SUBSURF')
    sub.levels = 1
    for x in (-0.4, 0, 0.4):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=(x, -0.33, 0.92), segments=48, ring_count=24)
        o = bpy.context.object
        o.scale = (1, 0.5, 1)
        suave(aplicar(o, preto))
    luzes_e_camera(alvo=(0, 0, 0.8), dist=5.2, alt=0.4, az=-20)


def svg_solido(arq, esp, m, nome, larg=1.6, ref=None):
    """Importa um SVG como curva, ajusta para a largura larg (m), extruda esp (m) e deixa de pé no plano XZ.
    ref: (escala, centro) de outro SVG do mesmo viewBox, para as camadas ficarem alinhadas."""
    antes = set(bpy.data.objects)
    bpy.ops.import_curve.svg(filepath=arq)
    novos = [o for o in bpy.data.objects if o not in antes and o.type == 'CURVE']
    ob = novos[0]
    for o in novos[1:]:
        bpy.data.objects.remove(o)
    pts = [ob.matrix_world @ p.co for sp in ob.data.splines for p in sp.bezier_points]
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    if ref is None:
        k = larg / (max(xs) - min(xs))
        c = ((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2)
    else:
        k, c = ref
    ob.data.dimensions = '2D'
    ob.data.fill_mode = 'BOTH'
    ob.data.extrude = esp / k
    ob.data.bevel_depth = esp * 0.3 / k
    ob.data.bevel_resolution = 4
    ob.data.resolution_u = 24
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.convert(target='MESH')
    ob = bpy.context.object
    ob.name = nome
    for v in ob.data.vertices:
        w = ob.matrix_world @ v.co
        v.co = ((w.x - c[0]) * k, -w.z * k, (w.y - c[1]) * k)
    ob.matrix_world = Matrix.Identity(4)
    return suave(aplicar(ob, m)), (k, c)


def whatsapp():
    """Ícone do WhatsApp em 3D: corpo verde (#25D366) e símbolo branco em relevo na frente."""
    obj = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'videos', 'objetos')
    verde = mat('verde', (0.008, 0.36, 0.07), rug=0.2, coat=1.0)
    branco = mat('branco', (0.78, 0.78, 0.78), rug=0.3, coat=0.5)
    corpo, ref = svg_solido(os.path.join(obj, 'whatsapp-contorno.svg'), 0.12, verde, 'corpo')
    simb, _ = svg_solido(os.path.join(obj, 'whatsapp-simbolo.svg'), 0.06, branco, 'simbolo', ref=ref)
    for o in (corpo, simb):
        o.location = (0, 0, 0.9)
    simb.location.y = -0.21
    luzes_e_camera(alvo=(0, 0, 0.9), dist=6.4, alt=0.35, az=-18)


def prisma(pts, esp, nome):
    """Polígono no plano XZ extrudado em Y (espessura esp)."""
    import bmesh
    me = bpy.data.meshes.new(nome)
    ob = bpy.data.objects.new(nome, me)
    bpy.context.scene.collection.objects.link(ob)
    bm = bmesh.new()
    vs = [bm.verts.new((x, 0, z)) for x, z in pts]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in r['geom']:
        if isinstance(v, bmesh.types.BMVert):
            v.co.y += esp
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    return ob


def porta():
    """Porta dianteira de carro usada (lataria), prata, vista de fora."""
    tinta = mat('tinta', (0.95, 0.66, 0.0), metal=0.55, rug=0.32, coat=1.0)
    preto = mat('preto', (0.03, 0.03, 0.03), rug=0.5)
    vidro = mat('vidro', (0.10, 0.13, 0.16), metal=0.2, rug=0.05, coat=1.0)
    borracha = mat('borracha', (0.02, 0.02, 0.02), rug=0.85)
    fora = [(0.0, 0.0), (1.02, 0.0), (1.10, 0.10), (1.12, 0.62), (1.06, 0.66), (0.62, 1.10),
            (0.06, 1.12), (0.0, 1.06)]
    pele = aplicar(prisma(fora, 0.07, 'pele'), tinta)
    furo = prisma([(0.08, 0.68), (0.98, 0.68), (0.60, 1.04), (0.10, 1.05)], 0.3, 'furo')
    furo.location.y = -0.1
    b = pele.modifiers.new('furo', 'BOOLEAN')
    b.object = furo
    b.operation = 'DIFFERENCE'
    bpy.context.view_layer.objects.active = pele
    bpy.ops.object.modifier_apply(modifier='furo')
    bpy.data.objects.remove(furo)
    suave(pele, bisel=0.012, seg=4)
    pele.modifiers['bisel'].limit_method = 'ANGLE'
    # vidro levemente recuado e borracha da linha de cintura
    v = aplicar(prisma([(0.08, 0.68), (0.98, 0.68), (0.60, 1.04), (0.10, 1.05)], 0.006, 'vidro'), vidro)
    v.location.y = 0.035
    aplicar(caixa_(0.92, 0.02, 0.025, (0.53, -0.002, 0.665)), borracha)
    # vinco da lateral
    vinco = aplicar(caixa_(1.06, 0.012, 0.018, (0.56, -0.004, 0.47)), tinta)
    suave(vinco, bisel=0.006)
    # maçaneta e base do retrovisor
    mac = aplicar(caixa_(0.17, 0.035, 0.035, (0.16, -0.02, 0.56)), tinta)
    suave(mac, bisel=0.015)
    aplicar(caixa_(0.09, 0.02, 0.06, (0.08, -0.008, 0.56)), preto)
    aplicar(prisma([(0.86, 0.66), (1.04, 0.66), (0.90, 0.80)], 0.06, 'retro'), preto).location.y = -0.04
    piv = bpy.data.objects.new('pivo_porta', None)
    bpy.context.scene.collection.objects.link(piv)
    for ob in list(bpy.context.scene.objects):
        if ob.type == 'MESH':
            # curvatura da lataria (em todas as peças, para maçaneta e vinco acompanharem)
            mw = ob.matrix_world.copy()
            for vtx in ob.data.vertices:
                w = mw @ vtx.co
                xx = w.x / 0.56 - 1
                w.y -= 0.05 * (1 - xx * xx) + 0.03 * (1 - ((w.z - 0.45) / 0.6) ** 2)
                w.x -= 0.56
                vtx.co = w
            ob.matrix_world = Matrix()
            ob.parent = piv
    bpy.context.scene.world.node_tree.nodes['Background'].inputs[1].default_value = 0.12
    luzes_e_camera(alvo=(0, 0, 0.56), dist=3.6, alt=0.35, lente=80, az=-36)


OBJETOS = dict(sirene=sirene, pino=pino, cartao=cartao, caixa=caixa, calendario=calendario, balao=balao, porta=porta, whatsapp=whatsapp)


def recortar(png):
    """Corta a margem transparente."""
    from PIL import Image
    im = Image.open(png)
    bb = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    if bb:
        m = 12
        im.crop((max(bb[0] - m, 0), max(bb[1] - m, 0), min(bb[2] + m, im.width), min(bb[3] + m, im.height))).save(png)


BALANCO = {'calendario': 18, 'balao': 30, 'whatsapp': 35}  # estes balançam (frente bonita); os outros dão a volta inteira


def giro(cena, nome, pasta, n):
    """Gira o objeto (todas as peças juntas) em volta do eixo vertical e salva n quadros com o mesmo recorte."""
    from PIL import Image
    piv = bpy.data.objects.new('pivo', None)
    cena.collection.objects.link(piv)
    for ob in list(cena.objects):
        if ob.type in ('MESH', 'FONT') and ob.parent is None:
            ob.parent = piv
    cena.render.resolution_x = cena.render.resolution_y = 520
    cena.cycles.samples = 28
    destino = os.path.join(pasta, nome + '_giro')
    os.makedirs(destino, exist_ok=True)
    arqs = []
    for k in range(n):
        if nome in BALANCO:
            ang = math.radians(BALANCO[nome]) * math.sin(2 * math.pi * k / n)
        else:
            ang = 2 * math.pi * k / n
        piv.rotation_euler = (0, 0, ang)
        f = os.path.abspath(os.path.join(destino, f'{k:03d}.png'))
        cena.render.filepath = f
        bpy.ops.render.render(write_still=True)
        arqs.append(f)
    caixa = None
    for f in arqs:
        bb = Image.open(f).getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
        if bb:
            caixa = bb if caixa is None else (min(caixa[0], bb[0]), min(caixa[1], bb[1]),
                                              max(caixa[2], bb[2]), max(caixa[3], bb[3]))
    for f in arqs:
        im = Image.open(f)
        im.crop((max(caixa[0] - 6, 0), max(caixa[1] - 6, 0), min(caixa[2] + 6, im.width),
                 min(caixa[3] + 6, im.height))).save(f)
    print('ok giro', destino, flush=True)


def main():
    pasta = sys.argv[1]
    os.makedirs(pasta, exist_ok=True)
    op = [a for a in sys.argv[2:] if a.startswith('--giro=')]
    nomes = [a for a in sys.argv[2:] if not a.startswith('--')] or list(OBJETOS)
    for nome in nomes:
        cena = limpar()
        OBJETOS[nome]()
        if op:
            giro(cena, nome, pasta, int(op[0].split('=')[1]))
            continue
        saida = os.path.abspath(os.path.join(pasta, nome + '.png'))
        cena.render.filepath = saida
        bpy.ops.render.render(write_still=True)
        recortar(saida)
        print('ok', saida, flush=True)


if __name__ == '__main__':
    main()
