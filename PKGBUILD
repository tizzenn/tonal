pkgname=tonal
pkgver=0.1.0
pkgrel=2
pkgdesc="Local music key, Camelot and tempo analyzer"
arch=('x86_64')
url="https://github.com/tizzenn/tonal"
license=('GPL-3.0-only')
depends=('python' 'pyside6' 'python-librosa' 'python-numpy' 'python-soundfile' 'ffmpeg')
makedepends=('git' 'python-build' 'python-installer' 'python-setuptools' 'python-wheel')
source=("${pkgname}::git+${url}.git#branch=main")
sha256sums=('SKIP')

build() {
  cd "$srcdir/$pkgname"
  python -m build --wheel --no-isolation
}

package() {
  cd "$srcdir/$pkgname"
  python -m installer --destdir="$pkgdir" dist/*.whl
}
