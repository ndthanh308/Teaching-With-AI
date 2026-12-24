def canh(scene, loi, m):
    v = m.Square(color=scene.mau["nhan"], stroke_width=6)
    scene.noi(loi[0], m.Create(v), run_time=1)
    c = scene.chu("Biến hình: $x^2+y^2=r^2$", 32, "phu").next_to(v, m.DOWN, buff=0.6)
    scene.noi(loi[1], m.ReplacementTransform(v, m.Circle(color=scene.mau["phu"], stroke_width=6)), m.FadeIn(c))
