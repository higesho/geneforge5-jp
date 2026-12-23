"""Hook points of Geneforge 5.exe (Steam build) for gen_hooks.py."""

PATTERNS = [
    ('draw_text', 0x46d770, 0x46d880),   # up to the font selection and the line height
    ('text_width', 0x46d620, 0x46d720),  # width of a string (start of its last character)
    ('draw_line', 0x46ff00, 0x4701e4),
    ('tex_draw', 0x479fa0, 0x479ff7),    # texture object's draw method: bound-texture cache
    ('tok_count', 0x4593d0, 0x459445),   # script token estimate: byte classes
    ('msg_line', 0x46d410, 0x46d4a2),    # adds a line to the message area; blanks bytes above 0x7f
    ('sprintf', 0x4a76c0, 0x4a771a),
]

VALUES = [
    ('draw_text', 'draw_text', 'start', 0x46d770),
    ('draw_line', 'draw_line', 'start', 0x46ff00),
    ('text_width', 'text_width', 'start', 0x46d620),
    ('cur_font', 'draw_text', 'abs', 0x700f30),
    ('font14', 'draw_text', 'abs', 0x63b580),
    ('font15', 'draw_text', 'abs', 0x63ac10),
    ('font16', 'draw_text', 'abs', 0x63af20),
    ('font24', 'draw_text', 'abs', 0x63b250),
    ('font12', 'draw_text', 'abs', 0x63a900),
    ('line_h', 'draw_text', 'abs', 0x700e20),
    ('pen_y', 'draw_line', 'abs', 0x700f38),
    ('pen_x', 'draw_line', 'abs', 0x700f34),
    ('charmap', 'draw_line', 'abs', 0x63b8b0),
    ('color_div', 'draw_line', 'abs', 0x5b0308),
    ('font_tex', 'draw_line', 'abs', 0x700f2c),
    ('alpha', 'draw_line', 'abs', 0x6448e4),
    ('zoom_a', 'draw_line', 'abs', 0x700b9c),
    ('zoom_b', 'draw_line', 'abs', 0x6448e8),
    ('bound_tex', 'tex_draw', 'abs', 0x5c309c),
    ('tok_class', 'tok_count', 'at', 0x459405),
    ('tok_digit', 'tok_count', 'at', 0x45940d),
    ('tok_other', 'tok_count', 'at', 0x459414),
    ('tok_letter', 'tok_count', 'at', 0x459435),
    ('msg_blank', 'msg_line', 'at', 0x46d43a),
    ('sprintf', 'sprintf', 'start', 0x4a76c0),
]
