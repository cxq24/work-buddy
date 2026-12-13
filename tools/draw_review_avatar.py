"""Draw an original illustrated analyst avatar for the review expert; requires Pillow."""
from pathlib import Path
from PIL import Image, ImageDraw


def main():
    scale = 3
    canvas = Image.new('RGB', (512 * scale, 512 * scale), '#fff4ee')
    d = ImageDraw.Draw(canvas)
    def box(values):
        return tuple(int(value * scale) for value in values)
    def ellipse(values, color):
        d.ellipse(box(values), fill=color)
    def rounded(values, radius, color):
        d.rounded_rectangle(box(values), radius=radius * scale, fill=color)
    def line(points, color, width):
        d.line([(x * scale, y * scale) for x, y in points], fill=color, width=width * scale, joint='curve')
    ellipse((24, 24, 488, 488), '#f8dcd2')
    ellipse((40, 40, 472, 472), '#fff9ef')
    rounded((72, 71, 302, 325), 22, '#ffffff')
    rounded((92, 94, 206, 107), 6, '#375868')
    rounded((92, 119, 263, 127), 4, '#e6dace')
    rounded((100, 233, 132, 285), 6, '#efb5a0')
    rounded((150, 202, 182, 285), 6, '#ed866f')
    rounded((200, 165, 232, 285), 6, '#cb6157')
    line([(95, 214), (151, 181), (198, 183), (257, 145)], '#375868', 6)
    ellipse((246, 134, 266, 154), '#375868')
    # Analyst with glasses, a coral jacket and an original note card.
    ellipse((272, 140, 425, 308), '#304d5a')
    rounded((254, 319, 462, 486), 73, '#cb6157')
    rounded((323, 286, 372, 349), 18, '#eab59a')
    ellipse((285, 162, 411, 307), '#f2c4a8')
    d.polygon([(x*scale, y*scale) for x,y in [(284,205),(299,158),(369,147),(413,185),(411,221),(369,188),(336,201)]], fill='#304d5a')
    for values in ((296,217,339,246), (357,217,400,246)):
        d.rounded_rectangle(box(values), radius=10*scale, outline='#304d5a', width=4*scale)
    line([(339, 229), (357, 229)], '#304d5a', 4)
    d.arc(box((333, 252, 367, 276)), 0, 180, fill='#a45a50', width=3*scale)
    rounded((169, 337, 345, 453), 18, '#375868')
    rounded((181, 349, 333, 441), 11, '#ffffff')
    rounded((198, 365, 270, 375), 4, '#cb6157')
    rounded((198, 391, 310, 398), 3, '#e6dace')
    rounded((198, 411, 287, 418), 3, '#e6dace')
    rounded((320, 397, 373, 433), 17, '#f2c4a8')
    ellipse((367, 66, 441, 140), '#375868')
    line([(384, 105), (397, 116), (423, 89)], '#fff9ef', 6)
    target = Path(__file__).resolve().parents[1] / 'experts/xhs-review-planner/avatars/expert.png'
    target.parent.mkdir(parents=True, exist_ok=True)
    canvas.resize((512, 512), Image.Resampling.LANCZOS).save(target, optimize=True)
    print(target)


if __name__ == '__main__':
    main()
