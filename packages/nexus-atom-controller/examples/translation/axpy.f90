subroutine axpy(n,a,x,y,out)
implicit none
integer,intent(in)::n
real(kind=8),intent(in)::a,x(n),y(n)
real(kind=8),intent(out)::out(n)
integer::i
do i=1,n
out(i)=a*x(i)+y(i)
end do
end subroutine axpy
