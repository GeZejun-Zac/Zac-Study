#include <algorithm>
#include "seqlist.cpp"				

void BubbleSort(RecType R[],int n)		
{	int i,j;
	bool exchange;
	for (i=0;i<n-1;i++) 
	{	exchange=false;					
		for (j=n-1;j>i;j--)				
			if (R[j].key<R[j-1].key)	
			{	std::swap(R[j],R[j-1]);		
				exchange=true;			
			}
		printf("  i=%d: 本趟结果为:",i);
		DispList(R,n);
		if (!exchange)					
			return;
	}
}

int main()
{
	int n=10;
	RecType R[MAXL];
	KeyType a[]={6,8,7,9,0,1,3,2,4,5};
	CreateList(R,a,n);
	printf("排序前:"); DispList(R,n);
	BubbleSort(R,n);
	printf("排序前:"); DispList(R,n);
	return 1;
}
