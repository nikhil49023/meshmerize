"""Independent simulator geometry. Never imported by the mission controller."""
import heapq
import math

class ArenaOracle:
    def __init__(self, layout):
        self.layout=layout
        half=layout['arena_size_mm']/2000
        def world(point):return (point[0]/1000-half,half-point[1]/1000)
        self.start=world(layout['start_mm'])
        self.heading=layout['start_heading_rad']
        self.checkpoints=[world(p) for p in layout['checkpoints_mm']]
        self.segments=[(*world(s[:2]),*world(s[2:])) for s in layout['segments_mm']]
        x0,y0,x1,y1=layout['finish_rect_mm']
        self.finish=(x0/1000-half,half-y1/1000,x1/1000-half,half-y0/1000)
        self.width=layout['line_width_mm']/1000
        points={self.start}
        for x,y,u,v in self.segments:
            if x!=u and y!=v:raise ValueError('Oracle requires orthogonal segments')
            points.update(((x,y),(u,v)))
            for a,b,c,d in self.segments:
                if y==v and a==c and min(x,u)<=a<=max(x,u) and min(b,d)<=y<=max(b,d):points.add((a,y))
                if x==u and b==d and min(y,v)<=b<=max(y,v) and min(a,c)<=x<=max(a,c):points.add((x,b))
            # Split at pad boundary: shortest route ends at its first entry.
            for fx in (self.finish[0],self.finish[2]):
                if y==v and self.finish[1]<=y<=self.finish[3] and min(x,u)<=fx<=max(x,u):points.add((fx,y))
            for fy in (self.finish[1],self.finish[3]):
                if x==u and self.finish[0]<=x<=self.finish[2] and min(y,v)<=fy<=max(y,v):points.add((x,fy))
        self.points=sorted(points);self.edges={p:{} for p in self.points}
        for segment in self.segments:
            ordered=sorted(p for p in self.points if self.distance_segment(p,segment)<1e-8)
            for a,b in zip(ordered,ordered[1:]):
                distance=math.dist(a,b);self.edges[a][b]=distance;self.edges[b][a]=distance
        distance={self.start:0.0};parent={};queue=[(0.0,self.start)];target=None
        while queue:
            cost,node=heapq.heappop(queue)
            if cost!=distance[node]:continue
            if self.inside_finish(node):target=node;break
            for neighbor,weight in self.edges[node].items():
                proposal=cost+weight
                if proposal<distance.get(neighbor,math.inf):
                    distance[neighbor]=proposal;parent[neighbor]=node;heapq.heappush(queue,(proposal,neighbor))
        self.shortest_distance=distance.get(target,math.inf);self.shortest_route=[]
        while target is not None:
            self.shortest_route.append(target);target=parent.get(target)
        self.shortest_route.reverse()

    @staticmethod
    def distance_segment(point,segment):
        x,y,u,v=segment;px,py=point
        t=max(0,min(1,((px-x)*(u-x)+(py-y)*(v-y))/((u-x)**2+(v-y)**2)))
        return math.hypot(px-x-t*(u-x),py-y-t*(v-y))

    def inside_finish(self,point):
        x,y=point;a,b,c,d=self.finish
        return a-1e-9<=x<=c+1e-9 and b-1e-9<=y<=d+1e-9

    def white(self,point):
        if self.inside_finish(point):return True
        x,y=point;r=self.width/2
        return any(min(a,c)-r<=x<=max(a,c)+r and min(b,d)-r<=y<=max(b,d)+r for a,b,c,d in self.segments)

    def on_track(self,point,tolerance=.025):
        return self.inside_finish(point) or min(self.distance_segment(point,s) for s in self.segments)<=tolerance
