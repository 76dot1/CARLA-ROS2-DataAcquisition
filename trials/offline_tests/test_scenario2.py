exec(open('test_click_long.py').read().split("mm = hz.minimap")[0])
visits = [100, 2500, 4999]
can = np.ones(len(route), bool)
hz.scenario(can, visits)
for j in hz.jets: print(j.key, j.kind, 'at', np.round(j.trigger_xy,1), 'path', j.path[0].round(1), '->', j.path[-1].round(1))
print('walkers', [(w.key, w.start.round(1)) for w in hz.walkers])
