import numpy as np
from numpy import cos, sin, sqrt
import scipy



def get_bingo(a, c, t, b, phi, equation):
    if equation == 20:
        fw = (a/t+cos(a/t))**(1/4) / (cos(c/b)**(1/2))
        M = 1 + 0.06*(a/t)**2*(a/c-1)+(1-c/a)*(0.0069*c/a-0.28*a/t)
        g = 1 + a/t * (1-sqrt(sin(phi))) / (a/c + 1)
    elif equation == 21:
        fw = (a/t+cos(a/t))**(1/4) / (cos(c/b)**(1/2))
        M = 1 + 0.06*(a/t)**2*(a/c-1)+(1-c/a)*(0.0069*c/a-0.28*a/t)
        g = 1 + 0.0316 * a/c * ( ( sin(phi) - 0.53) * ( (a/c)**(1.54) - 1.18*a/t + 1.35) - 2.6 ) * (sin(phi)**(a/t+0.175) - 1)*(0.53 * (a/c)**(1.54)-0.625*a/t+3.32) / (0.739*(a/c)**(1.54)-0.87*a/t+1)**2
    elif equation == 22:
        fw = (a/t+cos(a/t))**(1/4) / (cos(c/b)**(1/2))
        M = 1 + 0.06*(a/t)**2*(a/c-1)+(1-c/a)*(0.0069*c/a-0.28*a/t)
        g = 1 + (0.4 * a/c*(1-sin(phi)**(a/t))) / ((a/c)**2 - a/t + 1)
    elif equation == 221:
        fw = (a/t+cos(a/t))**(1/4) / (cos(c/b)**(1/2))
        D = 3.079476*(a/c)*(a/t) + 1.026492*(a/c) + np.sqrt(a/t) - 1.026492*(a/t)
        M = 1 - ((a/c) - 1) * (a/t)**(3/2) / D
        # t = 1
        g = 1 + (0.4 * a/c*(1-sin(phi)**(a/t))) / ((a/c)**2 - a/t + 1)
       
    elif equation == 2223:
        fw = (a/t+cos(a/t))**(1/4) / (cos(c/b)**(1/2))# * 1.05 * (a/c)**(0.05)
        D = 3.079476*(a/c)*(a/t) + 1.026492*(a/c) + np.sqrt(a/t) - 1.026492*(a/t)
        M = 1 - ((a/c) - 1) * (a/t)**(3/2) / D
       
        A = 0.656 - 1.367*sin(0.324 * (a**3/(c*t**2) - a**2/(b*t)) - a/t + 1.76)
        B = sin(phi) + 6.1
        g = 1 + (0.785*A*B + 4.02) / (A*B) * (sin(phi) - 1)
   
    elif equation == 23:
        fw = (a/t+cos(a/t))**(1/4) / (cos(c/b)**(1/2))
        M = 1 + 0.06*(a/t)**2*(a/c-1)+(1-c/a)*(0.0069*c/a-0.28*a/t)
        A = 0.656 - 1.367*sin(0.324 * (a**3/(c*t**2) - a**2/(b*t)) - a/t + 1.76)
        B = sin(phi) + 6.1
        g = 1 + (0.785*A*B + 4.02) / (A*B) * (sin(phi) - 1)
       
    elif equation == 25:
        fw = 0.13*c/b+0.13*a/t+1
        M = 1 + 0.223*a/t*(c/a-1)
        g = 1 + 0.554*a/t*(1-sin(phi)**(0.491**(a/c)))
       
    elif equation == 26:
        fw = (-0.608 + c/b - 0.811*a/t) / (-0.608 + c/b - 0.678*a/t)
        A = 0.644*c**2/(a*t)*(a**2/(c*t) - 0.0442)*(a/c*(1.103 - a/t) + 0.0442)
        M = (0.028 + A)*c/a + 0.972-A
        g = 1 - (0.127*a/c*(sin(phi)**(a/t) -1)) / ((cos(c/b) - 0.66) * ((a/c)**1.811 - 1.066*a/t + 0.992))
       
    elif equation == 27:
        fw = 1 - a/t * ((1.216*(c/b)**2 + 0.11) * (a/t - sqrt(0.751 + (c/b)**2)) - 0.119)
        A =   (-0.037*a/c - 0.046*a/t*((a/c)**2 - 15.413) * (a/t - 1.114) * (1.919*a/t - 0.489) - 0.06)*(a/c + 0.599)**(-1)
        M = (a/c)**A  
        A = a/c + 2 * a/t + 3.67
        B = -0.646489/(a/c + 0.0598)
        C = -0.287437*(1 - (sin(phi)))**(3/2)
        D = 0.443* (a/t - 0.187151) * (A * (-0.0166 * A - B + 0.409 * (c/b)**2) - 2.50/(a/c)) - 0.443 * C + 0.0204
        g = 1 + (1 - (sin(phi)))*D
       
    else:
        raise ValueError('Incorrect no equation exists')
   
    return fw,  M, g



def get_elliptic_integral2(minor, major):
    alpha = np.arccos(minor/major)
    k = np.sin(alpha)
    m = k**2
    E = scipy.special.ellipe(m)
    return E

def K_EE(a, c, phi, sigma):
    alpha = np.max(np.column_stack([a, c]), axis=1) # get major axis of ellipse
    beta = np.min(np.column_stack([a, c]), axis=1) # get minor axis of ellipse
    l = a * (c/alpha)**2 * sqrt((a/c)**2 * cos(phi)**2 + sin(phi)**2) # calculate l Eq. 11
    E = get_elliptic_integral2(beta, alpha) # calculate elliptical integral of the second kind
    K_EE = sigma * sqrt(np.pi*l) / E # calulate K_EE Eq. 12, note: Q = E^2
    return K_EE
   
   
if __name__ == "__main__":
    equation_number = 22 # Equation number from paper, options: 20, 21, 22, 23, 25, 26, 27
    a_c = np.array([1/10.0]) # unitless, range: 0.2 to 2.0
    a_t = np.array([0.1]) # unitless, range: 0 to 0.8
    c_b = np.array([0]) # unitless, range: 0 to 0.5
    phi = np.array([np.pi/2.0]) # units of radians, range: 0 to pi
   
    t = 0.0036 # units of length
    sigma = 1 # units of stress
   
    a = a_t * t
    c = a / a_c
    b = c / c_b
   
    K = K_EE(a, c, phi, sigma) * get_bingo(a, c, t, b, phi, equation_number) # units of stress * sqrt(length)