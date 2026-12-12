"""Create an original illustrated avatar. Requires Pillow."""
from pathlib import Path
from PIL import Image, ImageDraw


def main():
    scale = 3
    canvas = Image.new('RGB', (512 * scale, 512 * scale), '#f6efe2')
    draw = ImageDraw.Draw(canvas)
    def ellipse(box, fill):
        draw.ellipse(tuple(int(v * scale) for v in box), fill=fill)
    def rounded(box, radius, fill):
        draw.rounded_rectangle(tuple(int(v * scale) for v in box), radius=radius * scale, fill=fill)
    def polygon(points, fill):
        draw.polygon([(x * scale, y * scale) for x, y in points], fill=fill)
    ellipse((28, 25, 484, 481), '#e5dcca')
    ellipse((39, 33, 473, 467), '#fff8eb')
    # Illustrator holding a tool card, with editorial crop and warm palette.
    ellipse((113, 75, 367, 325), '#24392f')
    rounded((172, 254, 298, 359), 44, '#e4a88c')
    ellipse((142, 105, 340, 318), '#efbea0')
    ellipse((123, 197, 162, 246), '#efbea0')
    ellipse((322, 194, 359, 244), '#efbea0')
    polygon([(139, 167), (164, 94), (267, 82), (341, 129), (342, 179), (290, 148), (245, 120), (205, 164)], '#24392f')
    ellipse((184, 191, 197, 207), '#24392f')
    ellipse((278, 191, 291, 207), '#24392f')
    draw.arc((216*scale, 218*scale, 264*scale, 252*scale), 0, 180, fill='#8b4a40', width=4*scale)
    ellipse((164, 223, 198, 240), '#eaa58f')
    ellipse((278, 223, 312, 240), '#eaa58f')
    rounded((97, 308, 381, 499), 86, '#3b6b5c')
    polygon([(183, 309), (235, 350), (205, 377), (160, 324)], '#f9edda')
    polygon([(291, 308), (235, 350), (269, 377), (312, 324)], '#f9edda')
    rounded((238, 306, 439, 457), 24, '#d76d4b')
    rounded((254, 322, 423, 440), 14, '#fff8eb')
    rounded((272, 342, 337, 352), 5, '#3b6b5c')
    rounded((272, 365, 383, 374), 4, '#dfc8ad')
    rounded((272, 385, 367, 394), 4, '#dfc8ad')
    polygon([(377, 405), (406, 418), (384, 426)], '#d76d4b')
    rounded((207, 406, 278, 447), 20, '#efbea0')
    ellipse((385, 77, 444, 136), '#d76d4b')
    polygon([(404, 92), (404, 122), (426, 107)], '#fff8eb')
    path = Path(__file__).resolve().parents[1] / 'experts/xhs-tool-promoter/avatars/expert.png'
    canvas.resize((512, 512), Image.Resampling.LANCZOS).save(path, optimize=True)
    print(path)


if __name__ == '__main__':
    main()
