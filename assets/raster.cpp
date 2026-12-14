// Orthographic offline render pass for low-power devices. All input meshes come from Blender.
#include <algorithm>
#include <vector>
#include <cmath>
using namespace std;
struct V{float x,y,z,nx,ny,nz,r,g,b,gl,mt;};
extern "C" void render(V *points,int count,int *indices,int n,int w,int h,float *output) {
 vector<float> depth(w*h,-1e7);
 for(int i=0;i<n;i+=3){
  auto a=points[indices[i]],b=points[indices[i+1]],c=points[indices[i+2]];
  float k=(b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);
  if(abs(k)<.0001f)continue;
  int ymin=max(0,int(min({a.y,b.y,c.y}))),ymax=min(h-1,int(max({a.y,b.y,c.y})));
  int xmin=max(0,int(min({a.x,b.x,c.x}))),xmax=min(w-1,int(max({a.x,b.x,c.x})));
  for(int y=ymin;y<=ymax;y++)for(int x=xmin;x<=xmax;x++){
    float u=((x-a.x)*(c.y-a.y)-(y-a.y)*(c.x-a.x))/k;
    float v=(-(x-a.x)*(b.y-a.y)+(y-a.y)*(b.x-a.x))/k;
    float t=1-u-v;if(min({u,v,t})<-.00001f)continue;
    float z=t*a.z+u*b.z+v*c.z;
    int id=w*y+x;if(z<depth[id])continue;
    depth[id]=z;
    float *o=output+id*10;
    o[0]=t*a.nx+u*b.nx+v*c.nx;
    o[1]=t*a.ny+u*b.ny+v*c.ny;
    o[2]=t*a.nz+u*b.nz+v*c.nz;
    o[3]=a.r;o[4]=a.g;o[5]=a.b;o[6]=a.gl;o[7]=a.mt;o[8]=1;o[9]=z;
  }
 }
}
