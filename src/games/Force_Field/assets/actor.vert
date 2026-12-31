#version 330
in vec3 unit, base, axisX, axisY, axisZ;
in vec3 paint, style;
uniform vec3 eye;
uniform vec4 view;
uniform float shift;
out vec3 point, normal, pigment;
out float emission;
out vec3 localPoint;
void main(){
    vec3 v=unit;
    vec3 n=v;
    // Blend the unit sphere into bevelled armour or turned barrel stock.
    if(style.x>.5){
        vec3 s=sign(v);
        vec3 a=abs(v);
        if(style.x>1.5){
            float r=length(v.xy);
            v.xy*=.15+.85/max(.0001,r);
            n.xy*=.65+.35/max(.0001,r);
        } else {
            v.xy=s.xy*(.83+.17*a.xy);
        }
        v.z=s.z*(.83+.17*a.z);
    }
    float w=1.+style.y*v.z;
    n.z-=style.y*dot(n.xy,v.xy)/w;
    v.xy*=w;
    mat3 basis=mat3(axisX,axisY,axisZ);
    point=base+basis*v;
    normal=basis*(n/vec3(dot(axisX,axisX),dot(axisY,axisY),dot(axisZ,axisZ)));
    pigment=paint;
    localPoint=v;
    emission=style.z;
    vec3 delta=point-eye;
    float z=dot(delta.xy,view.xy);
    float x=dot(delta.xy,vec2(-view.y,view.x));
    gl_Position=vec4(x*view.z,shift*z-delta.z*view.w,z*1.0006-.06,z);
}
